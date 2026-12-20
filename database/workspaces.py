"""Variant 2.0: isolated experiment tables, account/session and workspace storage."""
from dataclasses import asdict
from datetime import datetime, timezone
from hashlib import sha256, pbkdf2_hmac
from secrets import token_urlsafe, token_bytes, compare_digest
from uuid import uuid4
from time import time
import re

from database.storage import SQLRepository, SCHEMA, EXP_COLUMNS
from engine.experiment import Experiment

SESSION_TTL = 7 * 86400
PASSWORD_ROUNDS = 600_000
ACCOUNT_TOKEN_TTL = {"verify": 86400, "reset": 1800}
GOOGLE_FLOW_TTL = 600
NO_PASSWORD = "!"
DUMMY_PASSWORD_HASH = "00" * 16 + ":" + "00" * 32
ACCOUNT_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS variant_users (
        id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
        password_hash TEXT NOT NULL, created_at BIGINT NOT NULL,
        platform_admin INTEGER NOT NULL DEFAULT 0 CHECK(platform_admin IN (0,1)))""",
    """CREATE TABLE IF NOT EXISTS variant_workspaces (
        id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS variant_members (
        workspace_id TEXT NOT NULL REFERENCES variant_workspaces(id),
        user_id TEXT NOT NULL REFERENCES variant_users(id),
        role TEXT NOT NULL CHECK(role IN ('owner','editor','viewer')),
        PRIMARY KEY(workspace_id,user_id))""",
    """CREATE TABLE IF NOT EXISTS variant_sessions (
        digest TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES variant_users(id),
        expires_at BIGINT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS variant_sessions_expiry ON variant_sessions(expires_at)",
    """CREATE TABLE IF NOT EXISTS variant_verified_emails (
        user_id TEXT PRIMARY KEY REFERENCES variant_users(id), verified_at BIGINT NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS variant_account_tokens (
        digest TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES variant_users(id),
        purpose TEXT NOT NULL CHECK(purpose IN ('verify','reset')), expires_at BIGINT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS variant_account_tokens_user ON variant_account_tokens(user_id,purpose)",
    """CREATE TABLE IF NOT EXISTS variant_google_accounts (
        subject TEXT PRIMARY KEY, user_id TEXT NOT NULL UNIQUE REFERENCES variant_users(id))""",
    """CREATE TABLE IF NOT EXISTS variant_google_flows (
        state_digest TEXT PRIMARY KEY, verifier_digest TEXT NOT NULL, nonce TEXT NOT NULL,
        user_id TEXT REFERENCES variant_users(id), session_digest TEXT, expires_at BIGINT NOT NULL,
        CHECK ((user_id IS NULL) = (session_digest IS NULL)))""",
    "CREATE INDEX IF NOT EXISTS variant_google_flows_expiry ON variant_google_flows(expires_at)",
    """CREATE TABLE IF NOT EXISTS variant_keys (
        id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL REFERENCES variant_workspaces(id),
        name TEXT NOT NULL, digest TEXT UNIQUE NOT NULL, prefix TEXT NOT NULL,
        created_at BIGINT NOT NULL, revoked_at BIGINT)""",
    """CREATE TABLE IF NOT EXISTS variant_invites (
        digest TEXT PRIMARY KEY, workspace_id TEXT NOT NULL REFERENCES variant_workspaces(id),
        role TEXT NOT NULL CHECK(role IN ('editor','viewer')), expires_at BIGINT NOT NULL,
        used_at BIGINT)""",
    """CREATE TABLE IF NOT EXISTS variant_audit (
        id TEXT PRIMARY KEY, workspace_id TEXT NOT NULL REFERENCES variant_workspaces(id),
        actor TEXT NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL, created_at BIGINT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS variant_audit_workspace ON variant_audit(workspace_id,created_at)",
    """CREATE TABLE IF NOT EXISTS variant_limits (
        bucket TEXT PRIMARY KEY, window_end BIGINT NOT NULL, hits INTEGER NOT NULL)""",
    """CREATE TABLE IF NOT EXISTS variant_admin_claim (
        id INTEGER PRIMARY KEY CHECK(id=1), user_id TEXT NOT NULL REFERENCES variant_users(id))""",
)

def now():
    return int(time())

def digest(value):
    return sha256(value.encode()).hexdigest()

def password_hash(password, salt=None):
    salt = salt or token_bytes(16)
    return salt.hex() + ":" + pbkdf2_hmac("sha256", password.encode(), salt, PASSWORD_ROUNDS).hex()

def verify_password(password, encoded):
    try:
        salt, _ = encoded.split(":")
        return compare_digest(password_hash(password, bytes.fromhex(salt)), encoded)
    except (ValueError, TypeError):
        return False

class GoogleAccountConflict(ValueError):
    """A Variant account already owns this email address or Google identity."""


class WorkspaceStore(SQLRepository):
    """Reuse transactional cohort algorithms with separate table names.

    An experiment's physical identifier is workspace UUID + public slug, never
    accepted from outside. The same slug can exist in different workspaces.
    Legacy API routes cannot address these tables.
    """
    def _execute(self, conn, sql, params=()):
        # Only application-authored identifiers are rewritten, never data values.
        sql = re.sub(r"\bab_(experiments|assignments|events|events_cohort_idx)\b", r"variant_ab_\1", sql)
        return super()._execute(conn, sql, params)

    def initialize(self):
        if self._schema_ready:
            return
        with self._lock:
            if self._schema_ready:
                return
            with self._transaction(write=True) as c:
                if self.database_url:
                    self._execute(c,"SELECT pg_advisory_xact_lock(741893202)")
                for statement in SCHEMA + ACCOUNT_SCHEMA:
                    self._execute(c,statement)
            self._schema_ready = True

    def _lock_workspace(self,c,wid):
        row = self._execute(c,"SELECT id FROM variant_workspaces WHERE id=?"+(" FOR UPDATE" if self.database_url else ""), (wid,)).fetchone()
        if not row:
            raise KeyError("Workspace not found")

    def _audit(self,c,wid,actor,action,detail=""):
        self._execute(c,"INSERT INTO variant_audit VALUES (?,?,?,?,?,?)",(uuid4().hex,wid,actor,action,detail[:200],now()))

    def audit(self,wid,actor,action,detail=""):
        with self._transaction(write=True) as c:
            self._audit(c,wid,actor,action,detail)

    def limit(self,key,max_hits,seconds):
        """Atomic fixed-window limit; expiry cleanup is bounded by time."""
        self.initialize()
        stamp=now()
        end=(stamp//seconds+1)*seconds
        bucket=digest(key)
        with self._transaction(write=True) as c:
            row=self._execute(c,"""INSERT INTO variant_limits(bucket,window_end,hits) VALUES(?,?,1)
                ON CONFLICT(bucket) DO UPDATE SET
                hits=CASE WHEN variant_limits.window_end<=? THEN 1 ELSE variant_limits.hits+1 END,
                window_end=CASE WHEN variant_limits.window_end<=? THEN excluded.window_end ELSE variant_limits.window_end END
                RETURNING hits""",(bucket,end,stamp,stamp)).fetchone()
            # Cheap periodic cleanup avoids an unbounded rate limit table.
            if stamp%60==0:
                self._execute(c,"DELETE FROM variant_limits WHERE window_end<?",(stamp,))
            return row["hits"]<=max_hits

    def _new_workspace(self,c,user_id,name):
        wid=uuid4().hex
        self._execute(c,"INSERT INTO variant_workspaces VALUES (?,?,?)",(wid,name,now()))
        self._execute(c,"INSERT INTO variant_members VALUES (?,?,?)",(wid,user_id,"owner"))
        self._audit(c,wid,user_id,"workspace.created",name)
        return wid

    def register(self,email,name,password):
        self.initialize()
        uid=uuid4().hex
        encoded=password_hash(password)
        with self._transaction(write=True) as c:
            r=self._execute(c,"INSERT INTO variant_users(id,email,name,password_hash,created_at) VALUES(?,?,?,?,?) ON CONFLICT(email) DO NOTHING",(uid,email,name,encoded,now()))
            if r.rowcount!=1:
                raise ValueError("Unable to create account with these details")
            self._new_workspace(c,uid,name+"'s workspace")
        return uid

    def login_session(self,email,password):
        self.initialize()
        with self._transaction() as c:
            row=self._execute(c,"SELECT id,password_hash FROM variant_users WHERE email=?",(email,)).fetchone()
        # Use an equivalent work factor for missing accounts.
        candidate = row["password_hash"] if row and row["password_hash"] != NO_PASSWORD else DUMMY_PASSWORD_HASH
        if not verify_password(password, candidate) or not row or row["password_hash"] == NO_PASSWORD:
            return None
        with self._transaction(write=True) as c:
            current = self._lock_user(c, row["id"])
            if current and current["password_hash"] == candidate:
                return self._insert_session(c, row["id"])
        return None

    def new_session(self,uid):
        with self._transaction(write=True) as c:
            return self._insert_session(c, uid)

    def _insert_session(self,c,uid):
        token=token_urlsafe(32)
        self._execute(c,"DELETE FROM variant_sessions WHERE user_id=? AND expires_at<=?",(uid,now()))
        # Limit stored sessions per user; excess logins expire older sessions.
        self._execute(c,"""DELETE FROM variant_sessions WHERE user_id=? AND digest NOT IN
            (SELECT digest FROM variant_sessions WHERE user_id=? ORDER BY expires_at DESC,digest LIMIT 9)""",(uid,uid))
        self._execute(c,"INSERT INTO variant_sessions VALUES(?,?,?)",(digest(token),uid,now()+SESSION_TTL))
        return token

    def session(self,token):
        self.initialize()
        if not token or len(token)>128:
            return None
        with self._transaction() as c:
            row=self._execute(c,"""SELECT u.id,u.email,u.name,u.platform_admin,(v.user_id IS NOT NULL) AS email_verified,
                (g.user_id IS NOT NULL) AS google_linked, (u.password_hash<>?) AS password_enabled
                FROM variant_sessions s JOIN variant_users u ON u.id=s.user_id
                LEFT JOIN variant_verified_emails v ON v.user_id=u.id
                LEFT JOIN variant_google_accounts g ON g.user_id=u.id
                WHERE s.digest=? AND s.expires_at>?""",(NO_PASSWORD,digest(token),now())).fetchone()
            # SQLite represents SQL booleans as integers.
            if row:
                account = dict(row)
                for key in ("email_verified", "google_linked", "password_enabled"):
                    account[key] = bool(account[key])
                return account
            return None

    def logout(self,token):
        self.initialize()
        if token:
            with self._transaction(write=True) as c:
                self._execute(c,"DELETE FROM variant_sessions WHERE digest=?",(digest(token),))

    def change_password(self,user,current,new):
        with self._transaction() as c:
            row=self._execute(c,"SELECT password_hash FROM variant_users WHERE id=?",(user,)).fetchone()
        if not row or not verify_password(current,row["password_hash"]):
            raise ValueError("Current password is incorrect")
        encoded=password_hash(new)
        with self._transaction(write=True) as c:
            result=self._execute(c,"UPDATE variant_users SET password_hash=? WHERE id=? AND password_hash=?",(encoded,user,row["password_hash"]))
            if result.rowcount!=1:
                raise ValueError("Password changed; sign in again")
            self._revoke_password_credentials(c, user)
            return self._insert_session(c, user)

    def _lock_user(self, conn, uid):
        lock = " FOR UPDATE" if self.database_url else ""
        return self._execute(conn, "SELECT email,password_hash FROM variant_users WHERE id=?" + lock, (uid,)).fetchone()

    def confirm_password(self, uid, password):
        with self._transaction() as conn:
            row = self._execute(conn, "SELECT password_hash FROM variant_users WHERE id=?", (uid,)).fetchone()
        if not row or row["password_hash"] == NO_PASSWORD or not verify_password(password, row["password_hash"]):
            raise ValueError("Current password is incorrect")

    def start_google_flow(self, state, verifier, nonce, uid=None, session_token=None):
        stamp = now()
        with self._transaction(write=True) as conn:
            self._execute(conn, "DELETE FROM variant_google_flows WHERE expires_at<=?", (stamp,))
            self._execute(conn, "INSERT INTO variant_google_flows VALUES (?,?,?,?,?,?)",
                          (digest(state), digest(verifier), nonce, uid, digest(session_token) if session_token else None,
                           stamp + GOOGLE_FLOW_TTL))

    def consume_google_flow(self, state, verifier):
        with self._transaction(write=True) as conn:
            row = self._execute(conn, """DELETE FROM variant_google_flows
                WHERE state_digest=? AND verifier_digest=? AND expires_at>?
                RETURNING nonce,user_id,session_digest""", (digest(state), digest(verifier), now())).fetchone()
            return dict(row) if row else None

    def _google_user(self, conn, subject):
        row = self._execute(conn, "SELECT user_id FROM variant_google_accounts WHERE subject=?", (subject,)).fetchone()
        return row["user_id"] if row else None

    def google_session(self, subject, email, name):
        with self._transaction(write=True) as conn:
            uid = self._google_user(conn, subject)
            if not uid:
                new_uid = uuid4().hex
                created = self._execute(conn, """INSERT INTO variant_users(id,email,name,password_hash,created_at)
                    VALUES (?,?,?,?,?) ON CONFLICT(email) DO NOTHING""", (new_uid, email, name, NO_PASSWORD, now()))
                if created.rowcount == 1:
                    linked = self._execute(conn, "INSERT INTO variant_google_accounts VALUES (?,?) ON CONFLICT DO NOTHING",
                                           (subject, new_uid))
                    if linked.rowcount != 1:
                        raise GoogleAccountConflict
                    self._new_workspace(conn, new_uid, name + "'s workspace")
                    return self._insert_session(conn, new_uid), True
                # A concurrent Google signup may have just created this exact identity.
                uid = self._google_user(conn, subject)
                if not uid:
                    raise GoogleAccountConflict
            self._lock_user(conn, uid)
            return self._insert_session(conn, uid), False

    def link_google_account(self, uid, session_token, subject):
        with self._transaction(write=True) as conn:
            self._lock_user(conn, uid)
            lock = " FOR UPDATE" if self.database_url else ""
            session = self._execute(conn, """SELECT 1 FROM variant_sessions
                WHERE digest=? AND user_id=? AND expires_at>?""" + lock, (digest(session_token), uid, now())).fetchone()
            if not session:
                raise GoogleAccountConflict
            linked = self._execute(conn, "INSERT INTO variant_google_accounts VALUES (?,?) ON CONFLICT DO NOTHING",
                                   (subject, uid))
            if linked.rowcount != 1 and self._google_user(conn, subject) != uid:
                raise GoogleAccountConflict

    def _revoke_password_credentials(self, conn, uid):
        self._execute(conn, "DELETE FROM variant_sessions WHERE user_id=?", (uid,))
        self._execute(conn, "DELETE FROM variant_account_tokens WHERE user_id=? AND purpose='reset'", (uid,))

    def issue_account_token(self, email, purpose):
        token = token_urlsafe(32)
        with self._transaction(write=True) as conn:
            lock = " FOR UPDATE" if self.database_url else ""
            user = self._execute(conn, "SELECT id,password_hash FROM variant_users WHERE email=?" + lock, (email,)).fetchone()
            if not user or user["password_hash"] == NO_PASSWORD:
                return None
            uid = user["id"]
            verified = self._execute(conn, "SELECT 1 FROM variant_verified_emails WHERE user_id=?", (uid,)).fetchone()
            if bool(verified) != (purpose == "reset"):
                return None
            stamp = now()
            self._execute(conn, "DELETE FROM variant_account_tokens WHERE user_id=? AND expires_at<=?", (uid, stamp))
            self._execute(conn, "INSERT INTO variant_account_tokens VALUES (?,?,?,?)",
                          (digest(token), uid, purpose, stamp + ACCOUNT_TOKEN_TTL[purpose]))
        return token

    def _consume_account_token(self, conn, token, purpose, expected_uid=None):
        token_digest = digest(token)
        match = self._execute(conn, """SELECT user_id FROM variant_account_tokens
            WHERE digest=? AND purpose=? AND expires_at>?""", (token_digest, purpose, now())).fetchone()
        if match and (expected_uid is None or match["user_id"] == expected_uid):
            uid = match["user_id"]
            user = self._lock_user(conn, uid)
            if user:
                consumed = self._execute(conn, "DELETE FROM variant_account_tokens WHERE digest=? AND expires_at>?",
                                         (token_digest, now()))
                if consumed.rowcount == 1:
                    return uid, user["email"]
        raise ValueError("This link is invalid or expired. Request a new one.")

    def verify_email(self, uid, token):
        with self._transaction(write=True) as conn:
            self._consume_account_token(conn, token, "verify", expected_uid=uid)
            self._execute(conn, "INSERT INTO variant_verified_emails VALUES (?,?) ON CONFLICT(user_id) DO NOTHING",
                          (uid, now()))
            self._execute(conn, "DELETE FROM variant_account_tokens WHERE user_id=? AND purpose='verify'", (uid,))

    def reset_password(self, token, new_password):
        encoded = password_hash(new_password)
        with self._transaction(write=True) as conn:
            uid, email = self._consume_account_token(conn, token, "reset")
            self._execute(conn, "UPDATE variant_users SET password_hash=? WHERE id=?", (encoded, uid))
            self._revoke_password_credentials(conn, uid)
        return email

    def workspaces(self,uid):
        with self._transaction() as c:
            return [dict(r) for r in self._execute(c,"""SELECT w.id,w.name,m.role FROM variant_workspaces w
                JOIN variant_members m ON m.workspace_id=w.id WHERE m.user_id=? ORDER BY w.created_at,w.id""",(uid,)).fetchall()]

    def create_workspace(self,uid,name):
        with self._transaction(write=True) as c:
            self._execute(c,"SELECT id FROM variant_users WHERE id=?"+(" FOR UPDATE" if self.database_url else ""),(uid,)).fetchone()
            count=self._execute(c,"SELECT COUNT(*) AS n FROM variant_members WHERE user_id=? AND role='owner'",(uid,)).fetchone()["n"]
            if count>=5:
                raise ValueError("Maximum five owned workspaces per account")
            wid=self._new_workspace(c,uid,name)
            return {"id":wid,"name":name,"role":"owner"}

    def membership(self,uid,wid):
        with self._transaction() as c:
            row=self._execute(c,"SELECT role FROM variant_members WHERE workspace_id=? AND user_id=?",(wid,uid)).fetchone()
        return row["role"] if row else None

    def members(self,wid):
        with self._transaction() as c:
            return [dict(r) for r in self._execute(c,"""SELECT u.id,u.name,u.email,m.role FROM variant_members m
                JOIN variant_users u ON u.id=m.user_id WHERE m.workspace_id=? ORDER BY m.role,u.name""",(wid,)).fetchall()]

    def invite(self,wid,uid,role):
        token=token_urlsafe(32)
        with self._transaction(write=True) as c:
            self._lock_workspace(c,wid)
            # Cap outstanding invitations.
            count=self._execute(c,"SELECT COUNT(*) AS n FROM variant_invites WHERE workspace_id=? AND used_at IS NULL AND expires_at>?",(wid,now())).fetchone()["n"]
            if count>=10:
                raise ValueError("Maximum ten pending invitations")
            self._execute(c,"INSERT INTO variant_invites VALUES(?,?,?,?,NULL)",(digest(token),wid,role,now()+86400))
            self._audit(c,wid,uid,"invite.created",role)
        return {"code":token,"expires_in":86400,"role":role}

    def accept(self,uid,code):
        with self._transaction(write=True) as c:
            r=self._execute(c,"SELECT workspace_id,role FROM variant_invites WHERE digest=? AND expires_at>? AND used_at IS NULL"+(" FOR UPDATE" if self.database_url else ""),(digest(code),now())).fetchone()
            if not r:
                raise ValueError("Invitation is invalid or expired")
            wid=r["workspace_id"]
            self._lock_workspace(c,wid)
            n=self._execute(c,"SELECT COUNT(*) AS n FROM variant_members WHERE workspace_id=?",(wid,)).fetchone()["n"]
            if n>=20:
                raise ValueError("Workspace member limit reached")
            self._execute(c,"INSERT INTO variant_members VALUES(?,?,?) ON CONFLICT(workspace_id,user_id) DO NOTHING",(wid,uid,r["role"]))
            self._execute(c,"UPDATE variant_invites SET used_at=? WHERE digest=?",(now(),digest(code)))
            self._audit(c,wid,uid,"invite.accepted")
        return {"workspace_id":wid}

    def remove_member(self,wid,actor,uid):
        with self._transaction(write=True) as c:
            res=self._execute(c,"DELETE FROM variant_members WHERE workspace_id=? AND user_id=? AND role<>'owner'",(wid,uid))
            if res.rowcount!=1:
                raise ValueError("Member not found or is an owner")
            self._audit(c,wid,actor,"member.removed",uid)

    def new_key(self,wid,uid,name):
        raw="vsk_"+token_urlsafe(32)
        kid=uuid4().hex
        with self._transaction(write=True) as c:
            self._lock_workspace(c,wid)
            count=self._execute(c,"SELECT COUNT(*) AS n FROM variant_keys WHERE workspace_id=? AND revoked_at IS NULL",(wid,)).fetchone()["n"]
            if count>=10:
                raise ValueError("Maximum ten active keys")
            self._execute(c,"INSERT INTO variant_keys VALUES(?,?,?,?,?,?,NULL)",(kid,wid,name,digest(raw),raw[:12],now()))
            self._audit(c,wid,uid,"key.created",name)
        return {"id":kid,"name":name,"key":raw}

    def keys(self,wid):
        with self._transaction() as c:
            return [dict(r) for r in self._execute(c,"SELECT id,name,prefix,created_at,revoked_at FROM variant_keys WHERE workspace_id=? ORDER BY created_at DESC LIMIT 100",(wid,)).fetchall()]

    def key_workspace(self,raw):
        self.initialize()
        if not raw or not raw.startswith("vsk_") or len(raw)>100:
            return None
        with self._transaction() as c:
            r=self._execute(c,"SELECT id,workspace_id FROM variant_keys WHERE digest=? AND revoked_at IS NULL",(digest(raw),)).fetchone()
        return dict(r) if r else None

    def revoke_key(self,wid,uid,kid):
        with self._transaction(write=True) as c:
            r=self._execute(c,"UPDATE variant_keys SET revoked_at=? WHERE workspace_id=? AND id=? AND revoked_at IS NULL",(now(),wid,kid))
            if r.rowcount!=1:
                raise KeyError("Active key not found")
            self._audit(c,wid,uid,"key.revoked",kid)

    @staticmethod
    def physical(wid,slug):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,96}",slug):
            raise ValueError("Experiment ID must be 1–96 letters, digits, underscores or hyphens")
        return wid+":"+slug

    @staticmethod
    def public(result,slug):
        return {**result,"experiment_id":slug}

    def experiment_create(self,wid,actor,payload):
        slug=payload["experiment_id"]
        physical=self.physical(wid,slug)
        exp=Experiment(**{**payload,"experiment_id":physical})
        with self._transaction(write=True) as c:
            self._lock_workspace(c,wid)
            n=self._execute(c,"SELECT COUNT(*) AS n FROM ab_experiments WHERE experiment_id LIKE ?",(wid+":%",)).fetchone()["n"]
            if n>=30:
                raise ValueError("Maximum thirty experiments per workspace")
            r=self._execute(c,f"INSERT INTO ab_experiments ({EXP_COLUMNS}) VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(experiment_id) DO NOTHING",
                (physical,exp.name,exp.description,exp.control,exp.treatment,exp.primary_metric,exp.status.value,exp.treatment_allocation,exp.created_at.isoformat()))
            if r.rowcount!=1:
                raise ValueError("Experiment ID already exists in this workspace")
            self._audit(c,wid,actor,"experiment.created",slug)
        return self.public(asdict(exp),slug)

    def experiment_list(self,wid):
        with self._transaction() as c:
            rows=self._execute(c,f"SELECT {EXP_COLUMNS} FROM ab_experiments WHERE experiment_id LIKE ? ORDER BY created_at DESC",(wid+":%",)).fetchall()
            return [self.public(asdict(self._experiment(r)),r["experiment_id"].split(":",1)[1]) for r in rows]

    def experiment_transition(self,wid,actor,slug,status):
        result=self.transition(self.physical(wid,slug),status)
        self.audit(wid,actor,"experiment."+status,slug)
        return self.public(result,slug)

    def experiment_assign(self,wid,slug,participant):
        return self.public(self.assign(self.physical(wid,slug),participant),slug)

    def experiment_report(self,wid,slug,alpha):
        return self.public(self.report(self.physical(wid,slug),alpha),slug)

    def experiment_event(self,wid,payload):
        slug=payload["experiment_id"]
        exp=self.physical(wid,slug)
        event_id=payload["event_id"]
        r=self.record_event(**{**payload,"experiment_id":exp,"event_id":digest(exp+":"+event_id)})
        return {**self.public(r,slug),"event_id":event_id}

    def experiment_import(self,wid,actor,slug,rows):
        exp=self.physical(wid,slug)
        rows=[{**r,"event_id":digest(exp+":"+r["event_id"]) if r["event_id"] else ""} for r in rows]
        result=self.import_rows(exp,rows)
        self.audit(wid,actor,"experiment.imported",slug)
        return result

    def audit_list(self,wid):
        with self._transaction() as c:
            return [dict(r) for r in self._execute(c,"SELECT actor,action,detail,created_at FROM variant_audit WHERE workspace_id=? ORDER BY created_at DESC,id DESC LIMIT 100",(wid,)).fetchall()]

    def claim_admin(self,uid):
        with self._transaction(write=True) as c:
            r=self._execute(c,"INSERT INTO variant_admin_claim VALUES(1,?) ON CONFLICT(id) DO NOTHING",(uid,))
            if r.rowcount!=1:
                raise ValueError("Platform administrator has already been configured")
            self._execute(c,"UPDATE variant_users SET platform_admin=1 WHERE id=?",(uid,))

    def admin_summary(self):
        with self._transaction() as c:
            counts={}
            for label,table in (("users","variant_users"),("workspaces","variant_workspaces"),("experiments","ab_experiments"),("participants","ab_assignments"),("events","ab_events")):
                counts[label]=self._execute(c,f"SELECT COUNT(*) AS n FROM {table}").fetchone()["n"]
            return counts
