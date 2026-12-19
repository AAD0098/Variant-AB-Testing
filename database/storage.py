"""Transactional Postgres repository; SQLite is an explicit local test adapter."""
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timezone
from math import isfinite
from threading import Lock
from typing import Optional
import sqlite3

from engine.assignment import AssignmentEngine
from engine.decision import decide
from engine.experiment import Experiment, ExperimentStatus
from engine.metrics import VariantMetrics
from engine.planning import enrich_report

SCHEMA = (
    """CREATE TABLE IF NOT EXISTS ab_experiments (
        experiment_id TEXT PRIMARY KEY, name TEXT NOT NULL, description TEXT NOT NULL,
        control TEXT NOT NULL, treatment TEXT NOT NULL, primary_metric TEXT NOT NULL,
        status TEXT NOT NULL CHECK (status IN ('draft','running','paused','completed')),
        treatment_allocation DOUBLE PRECISION NOT NULL CHECK (treatment_allocation > 0 AND treatment_allocation < 1),
        created_at TEXT NOT NULL, CHECK (control <> treatment)
    )""",
    """CREATE TABLE IF NOT EXISTS ab_assignments (
        experiment_id TEXT NOT NULL REFERENCES ab_experiments(experiment_id),
        user_id TEXT NOT NULL, variant TEXT NOT NULL, assigned_at TEXT NOT NULL,
        PRIMARY KEY (experiment_id, user_id)
    )""",
    """CREATE TABLE IF NOT EXISTS ab_events (
        event_id TEXT PRIMARY KEY, experiment_id TEXT NOT NULL, user_id TEXT NOT NULL,
        event_type TEXT NOT NULL, value DOUBLE PRECISION NOT NULL CHECK (value >= 0),
        timestamp TEXT NOT NULL,
        FOREIGN KEY (experiment_id, user_id) REFERENCES ab_assignments(experiment_id,user_id)
    )""",
    "CREATE INDEX IF NOT EXISTS ab_events_cohort_idx ON ab_events(experiment_id, user_id, event_type)",
)
EXP_COLUMNS = "experiment_id,name,description,control,treatment,primary_metric,status,treatment_allocation,created_at"
EVENT_COLUMNS = "event_id,experiment_id,user_id,event_type,value,timestamp"


class SQLRepository:
    """Use short-lived connections, atomic transactions and stable assignments.

    PostgreSQL locks the experiment row for lifecycle changes and mutations.
    A report is calculated in one SQL statement so all cohort counts share a snapshot.
    """
    def __init__(self, *, database_url: Optional[str] = None, sqlite_path: Optional[str] = None):
        if bool(database_url) == bool(sqlite_path):
            raise ValueError("configure exactly one database")
        self.database_url = database_url
        self.sqlite_path = sqlite_path
        self.kind = "postgresql" if database_url else "sqlite"
        self._schema_ready = False
        self._lock = Lock()

    def _execute(self, conn, sql, params=()):
        # All SQL is application-authored. User values remain bound parameters.
        return conn.execute(sql.replace("?", "%s") if self.database_url else sql, params)

    @contextmanager
    def _transaction(self, write=False):
        if self.database_url:
            import psycopg
            from psycopg.rows import dict_row
            conn = psycopg.connect(self.database_url, connect_timeout=8, row_factory=dict_row,
                                   prepare_threshold=None)
        else:
            conn = sqlite3.connect(self.sqlite_path, timeout=10)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
        try:
            if not self.database_url and write:
                conn.execute("BEGIN IMMEDIATE")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self):
        if self._schema_ready:
            return
        with self._lock:
            if self._schema_ready:
                return
            with self._transaction(write=True) as conn:
                if self.database_url:
                    # Serialize schema initialization across serverless instances.
                    self._execute(conn, "SELECT pg_advisory_xact_lock(741893201)")
                for statement in SCHEMA:
                    self._execute(conn, statement)
            self._schema_ready = True

    def health(self):
        self.initialize()
        with self._transaction() as conn:
            for table in ("ab_experiments", "ab_assignments", "ab_events"):
                self._execute(conn, f"SELECT 1 FROM {table} LIMIT 0")
        return {"status": "ok", "storage": self.kind, "schema_ready": True}

    @staticmethod
    def _experiment(row):
        data = dict(row)
        data["created_at"] = datetime.fromisoformat(data["created_at"])
        return Experiment(**data)

    def _get(self, conn, exp_id, lock=False):
        suffix = " FOR UPDATE" if lock and self.database_url else ""
        row = self._execute(conn, f"SELECT {EXP_COLUMNS} FROM ab_experiments WHERE experiment_id=?{suffix}", (exp_id,)).fetchone()
        if row is None:
            raise KeyError(f"unknown experiment: {exp_id}")
        return self._experiment(row)

    def create(self, **kwargs):
        exp = Experiment(**kwargs)
        self.initialize()
        with self._transaction(write=True) as conn:
            result = self._execute(conn, f"INSERT INTO ab_experiments ({EXP_COLUMNS}) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(experiment_id) DO NOTHING",
                (exp.experiment_id,exp.name,exp.description,exp.control,exp.treatment,exp.primary_metric,
                 exp.status.value,exp.treatment_allocation,exp.created_at.isoformat()))
            if result.rowcount != 1:
                raise ValueError("experiment ID already exists")
        return asdict(exp)

    def list_experiments(self):
        self.initialize()
        with self._transaction() as conn:
            rows = self._execute(conn, f"SELECT {EXP_COLUMNS} FROM ab_experiments ORDER BY created_at, experiment_id").fetchall()
            return [asdict(self._experiment(row)) for row in rows]

    def transition(self, exp_id, status):
        self.initialize()
        with self._transaction(write=True) as conn:
            exp = self._get(conn, exp_id, lock=True).transition(status)
            self._execute(conn, "UPDATE ab_experiments SET status=? WHERE experiment_id=?", (exp.status.value, exp_id))
            return asdict(exp)

    def assign(self, exp_id, user_id):
        if not isinstance(user_id, str) or not user_id.strip() or len(user_id) > 200:
            raise ValueError("user ID must be nonempty and at most 200 characters")
        self.initialize()
        with self._transaction(write=True) as conn:
            exp = self._get(conn, exp_id, lock=True)
            existing = self._execute(conn, "SELECT variant FROM ab_assignments WHERE experiment_id=? AND user_id=?", (exp_id,user_id)).fetchone()
            if existing:
                variant = existing["variant"]
            else:
                if exp.status != ExperimentStatus.RUNNING:
                    raise ValueError("experiment must be running to assign new users")
                variant = exp.treatment if AssignmentEngine.bucket(user_id, exp_id) < exp.treatment_allocation else exp.control
                self._execute(conn, "INSERT INTO ab_assignments (experiment_id,user_id,variant,assigned_at) VALUES (?,?,?,?)",
                    (exp_id,user_id,variant,datetime.now(timezone.utc).isoformat()))
            return {"experiment_id":exp_id,"user_id":user_id,"variant":variant}

    def record_event(self, **item):
        for key in ("event_id", "experiment_id", "user_id", "event_type"):
            if not isinstance(item[key], str) or not item[key].strip() or len(item[key]) > 200:
                raise ValueError(f"{key} must be nonempty and at most 200 characters")
        if not isfinite(item["value"]) or item["value"] < 0:
            raise ValueError("event value must be finite and nonnegative")
        self.initialize()
        with self._transaction(write=True) as conn:
            exp = self._get(conn, item["experiment_id"], lock=True)
            existing = self._execute(conn,f"SELECT {EVENT_COLUMNS} FROM ab_events WHERE event_id=?", (item["event_id"],)).fetchone()
            if existing:
                result = dict(existing)
                if any(result[key] != value for key,value in item.items()):
                    raise ValueError("event_id already exists with different data")
                return result
            if exp.status != ExperimentStatus.RUNNING:
                raise ValueError("experiment must be running to record new events")
            assigned = self._execute(conn,"SELECT 1 FROM ab_assignments WHERE experiment_id=? AND user_id=?", (item["experiment_id"],item["user_id"])).fetchone()
            if assigned is None:
                raise ValueError("user must be assigned before recording events")
            self._execute(conn, f"INSERT INTO ab_events ({EVENT_COLUMNS}) VALUES (?,?,?,?,?,?) ON CONFLICT(event_id) DO NOTHING",
                (item["event_id"],item["experiment_id"],item["user_id"],item["event_type"],item["value"],datetime.now(timezone.utc).isoformat()))
            result = dict(self._execute(conn,f"SELECT {EVENT_COLUMNS} FROM ab_events WHERE event_id=?", (item["event_id"],)).fetchone())
            if any(result[key] != value for key,value in item.items()):
                raise ValueError("event_id already exists with different data")
            return result

    def report(self, exp_id, alpha=0.05):
        self.initialize()
        with self._transaction() as conn:
            exp = self._get(conn, exp_id)
            rows = self._execute(conn, """SELECT a.variant, COUNT(DISTINCT a.user_id) AS assigned_users,
                COUNT(DISTINCT CASE WHEN e.event_type=? THEN a.user_id END) AS conversions,
                COUNT(e.event_id) AS event_count FROM ab_assignments a LEFT JOIN ab_events e
                ON e.experiment_id=a.experiment_id AND e.user_id=a.user_id
                WHERE a.experiment_id=? GROUP BY a.variant""", (exp.primary_metric,exp_id)).fetchall()
            by_variant = {row["variant"]: row for row in rows}
            metrics = {}
            for variant in (exp.control, exp.treatment):
                row = by_variant.get(variant)
                n, k, events = (row["assigned_users"],row["conversions"],row["event_count"]) if row else (0,0,0)
                metrics[variant] = VariantMetrics(variant,n,k,k/n if n else 0.0,events)
            return enrich_report({"experiment_id":exp_id,"status":exp.status.value,
                "metrics":{key:value.as_dict() for key,value in metrics.items()},
                "decision":decide(metrics[exp.control],metrics[exp.treatment],alpha)}, exp.control, exp.treatment, exp.treatment_allocation)

    def import_rows(self, exp_id, rows):
        """Atomically assign and ingest a bounded, fully validated CSV batch.

        Assignment-only rows are supported. Existing matching events are no-ops.
        Any conflict rolls back the entire batch, including new assignments.
        """
        self.initialize()
        assigned = recorded = duplicates = 0
        now = datetime.now(timezone.utc).isoformat()
        with self._transaction(write=True) as conn:
            exp = self._get(conn, exp_id, lock=True)
            if exp.status != ExperimentStatus.RUNNING:
                raise ValueError("experiment must be running to import data")
            for row in rows:
                user = row["user_id"]
                variant = exp.treatment if AssignmentEngine.bucket(user, exp_id) < exp.treatment_allocation else exp.control
                res = self._execute(conn, "INSERT INTO ab_assignments (experiment_id,user_id,variant,assigned_at) VALUES (?,?,?,?) ON CONFLICT(experiment_id,user_id) DO NOTHING", (exp_id,user,variant,now))
                assigned += res.rowcount
                if not row["event_id"]:
                    continue
                item = {"event_id":row["event_id"], "experiment_id":exp_id, "user_id":user,
                        "event_type":row["event_type"],"value":row["value"]}
                res = self._execute(conn, f"INSERT INTO ab_events ({EVENT_COLUMNS}) VALUES (?,?,?,?,?,?) ON CONFLICT(event_id) DO NOTHING",
                    (item["event_id"],exp_id,user,item["event_type"],item["value"],now))
                if res.rowcount:
                    recorded += 1
                else:
                    existing = self._execute(conn,f"SELECT {EVENT_COLUMNS} FROM ab_events WHERE event_id=?", (item["event_id"],)).fetchone()
                    if any(existing[k] != v for k,v in item.items()):
                        raise ValueError("event ID conflicts with existing data; batch was rolled back")
                    duplicates += 1
        return {"rows":len(rows),"assigned":assigned,"events":recorded,"duplicates":duplicates}
