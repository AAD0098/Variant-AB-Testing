"""End-to-end tests with isolated on-disk SQLite; production uses PostgreSQL."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from api.main import app

class VariantTwoTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.env=patch.dict(os.environ,{"AB_TEST_SQLITE_PATH":str(Path(self.tmp.name)/"variant.db"),
           "AB_API_KEY":"legacy-secret","VARIANT_ADMIN_SETUP_TOKEN":"test-admin-setup-token-only-123456789"},clear=True)
        self.env.start()
        self.headers={"X-Variant-Request":"1"}
        self.a=TestClient(app)
        self.b=TestClient(app)
        self.api="/api/v2"
        self.aw=self.register(self.a,"alice")
        self.bw=self.register(self.b,"bob")
        self.ah={**self.headers,"X-Workspace-ID":self.aw}
        self.bh={**self.headers,"X-Workspace-ID":self.bw}
    def tearDown(self):
        self.a.close();self.b.close();self.env.stop();self.tmp.cleanup()
    def register(self,client,name):
        r=client.post(self.api+"/auth/signup",headers=self.headers,json={"name":name,"email":name+"@example.test","password":"long-test-passphrase"})
        self.assertEqual(r.status_code,201,r.text)
        return client.get(self.api+"/me").json()["workspaces"][0]["id"]
    def request(self,client,method,path,headers=None,**kwargs):
        return client.request(method,self.api+path,headers=headers or self.ah,**kwargs)
    def experiment(self,client,headers,slug="checkout"):
        r=self.request(client,"POST","/experiments",headers,json={"experiment_id":slug,"name":"Checkout","control":"A","treatment":"B"})
        self.assertEqual(r.status_code,201,r.text)
        self.assertEqual(self.request(client,"POST","/experiments/"+slug+"/status/running",headers).status_code,200)
    def test_same_slug_different_workspace_and_legacy_isolation(self):
        self.experiment(self.a,self.ah)
        self.assertEqual(self.request(self.b,"GET","/experiments",self.bh).json(),[])
        self.assertEqual(self.request(self.b,"GET","/experiments/checkout/report",self.bh).status_code,404)
        self.assertEqual(self.request(self.b,"GET","/experiments",self.ah).status_code,404)
        self.experiment(self.b,self.bh)
        self.assertEqual(self.request(self.a,"POST","/experiments/checkout/assign/participant",self.ah).status_code,200)
        payload={"experiment_id":"checkout","user_id":"participant","event_id":"e1","event_type":"conversion"}
        self.assertEqual(self.request(self.a,"POST","/events",self.ah,json=payload).status_code,201)
        self.assertEqual(self.request(self.a,"POST","/events",self.ah,json=payload).status_code,201)
        a=self.request(self.a,"GET","/experiments/checkout/report",self.ah).json()
        b=self.request(self.b,"GET","/experiments/checkout/report",self.bh).json()
        self.assertEqual(sum(x["conversions"] for x in a["metrics"].values()),1)
        self.assertEqual(sum(x["conversions"] for x in b["metrics"].values()),0)
        self.assertEqual(self.a.get("/experiments",headers={"X-API-Key":"legacy-secret"}).json(),[])
    def test_sessions_and_csrf(self):
        self.assertEqual(self.a.get(self.api+"/me").status_code,200)
        self.assertEqual(self.a.post(self.api+"/workspaces",json={"name":"Blocked"}).status_code,403)
        self.assertEqual(self.a.post(self.api+"/workspaces",headers={**self.headers,"Sec-Fetch-Site":"cross-site"},json={"name":"Blocked"}).status_code,403)
        self.assertEqual(self.a.post(self.api+"/auth/logout",headers=self.headers).status_code,200)
        self.assertEqual(self.a.get(self.api+"/me").status_code,401)
        self.assertEqual(self.a.post(self.api+"/auth/login",headers=self.headers,json={"email":"alice@example.test","password":"wrong"}).status_code,401)
        r=self.a.post(self.api+"/auth/login",headers=self.headers,json={"email":"alice@example.test","password":"long-test-passphrase"})
        self.assertEqual(r.status_code,200)
        self.assertIn("HttpOnly",r.headers["set-cookie"])
        self.assertIn("SameSite=lax",r.headers["set-cookie"])
        self.assertEqual(self.a.get(self.api+"/me").json()["workspaces"][0]["id"],self.aw)
    def test_team_invitation_viewer_and_removal(self):
        self.experiment(self.a,self.ah)
        code=self.request(self.a,"POST","/invites",self.ah,json={"role":"viewer"}).json()["code"]
        self.assertEqual(self.request(self.b,"POST","/workspaces/join",self.bh,json={"code":code}).status_code,200)
        self.assertEqual(self.request(self.b,"POST","/workspaces/join",self.bh,json={"code":code}).status_code,400)
        headers={**self.headers,"X-Workspace-ID":self.aw}
        self.assertEqual(self.request(self.b,"GET","/experiments",headers).status_code,200)
        self.assertEqual(self.request(self.b,"POST","/experiments/checkout/status/paused",headers).status_code,403)
        self.assertEqual(self.request(self.b,"GET","/keys",headers).status_code,403)
        self.assertEqual(self.request(self.b,"GET","/members",headers).status_code,403)
        uid=self.b.get(self.api+"/me").json()["user"]["id"]
        self.assertEqual(self.request(self.a,"DELETE","/members/"+uid,self.ah).status_code,200)
        self.assertEqual(self.request(self.b,"GET","/experiments",headers).status_code,404)
    def test_sdk_and_revocation(self):
        self.experiment(self.a,self.ah)
        self.experiment(self.b,self.bh,"secret-test")
        r=self.request(self.a,"POST","/keys",self.ah,json={"name":"server"})
        self.assertEqual(r.status_code,201,r.text)
        key=r.json()
        sdk={"Authorization":"Bearer "+key["key"]}
        self.assertNotIn(key["key"],self.request(self.a,"GET","/keys",self.ah).text)
        self.assertEqual(self.request(self.a,"POST","/sdk/assign",sdk,json={"experiment_id":"secret-test","user_id":"u"}).status_code,404)
        payload={"experiment_id":"checkout","user_id":"u"}
        first=self.request(self.a,"POST","/sdk/assign",sdk,json=payload)
        self.assertEqual(first.status_code,200,first.text)
        self.assertEqual(self.request(self.a,"POST","/sdk/assign",sdk,json=payload).json(),first.json())
        event={**payload,"event_id":"order1","event_type":"conversion"}
        self.assertEqual(self.request(self.a,"POST","/sdk/track",sdk,json=event).status_code,201)
        self.assertEqual(self.request(self.a,"POST","/sdk/track",sdk,json=event).status_code,201)
        self.assertEqual(self.request(self.a,"GET","/experiments",sdk).status_code,400) # cookie alone does not supply workspace
        self.assertEqual(self.request(self.a,"DELETE","/keys/"+key["id"],self.ah).status_code,200)
        self.assertEqual(self.request(self.a,"POST","/sdk/assign",sdk,json=payload).status_code,401)
        self.assertEqual(self.a.get("/variant-sdk.mjs").text,Path("sdk/variant-sdk.mjs").read_text())
    def test_admin_and_password_change(self):
        self.assertEqual(self.request(self.a,"GET","/admin/summary").status_code,403)
        self.assertEqual(self.request(self.a,"POST","/admin/claim",json={"code":"not-correct-token-123456789"}).status_code,403)
        self.assertEqual(self.request(self.a,"POST","/admin/claim",json={"code":os.environ["VARIANT_ADMIN_SETUP_TOKEN"]}).status_code,200)
        self.assertEqual(self.request(self.a,"GET","/admin/summary").json()["users"],2)
        self.assertEqual(self.request(self.b,"POST","/admin/claim",self.bh,json={"code":os.environ["VARIANT_ADMIN_SETUP_TOKEN"]}).status_code,400)
        self.assertEqual(self.request(self.a,"POST","/auth/password",json={"current":"long-test-passphrase","new":"long-change-passphrase"}).status_code,200)
        self.assertEqual(self.a.get(self.api+"/me").status_code,200)
        self.assertEqual(self.a.post(self.api+"/auth/logout",headers=self.headers).status_code,200)
        self.assertEqual(self.a.post(self.api+"/auth/login",headers=self.headers,json={"email":"alice@example.test","password":"long-test-passphrase"}).status_code,401)
        self.assertEqual(self.a.post(self.api+"/auth/login",headers=self.headers,json={"email":"alice@example.test","password":"long-change-passphrase"}).status_code,200)
    def test_workspace_create_and_import_scope(self):
        r=self.request(self.a,"POST","/workspaces",json={"name":"Second"})
        self.assertEqual(r.status_code,201)
        other={**self.headers,"X-Workspace-ID":r.json()["id"]}
        self.experiment(self.a,self.ah)
        self.experiment(self.a,other)
        csv={"csv":"user_id,event_id,event_type\nu1,order,conversion\nu2,,\n"}
        for h in [self.ah,other]:
            r=self.request(self.a,"POST","/experiments/checkout/import",h,json=csv)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["events"],1)
            self.assertEqual(self.request(self.a,"POST","/experiments/checkout/import",h,json=csv).json()["duplicates"],1)

    def test_mobile_menu_exposes_sidebar_state(self):
        html=self.a.get("/").text
        self.assertIn('<aside class="sidebar" id="sidebar">',html)
        self.assertIn('aria-controls="sidebar" aria-expanded="false"',html)
        js=self.a.get("/dashboard.js").text
        self.assertIn('setAttribute("aria-expanded",String(open))',js)
        self.assertIn('setMobileMenu(false)',js)

if __name__=="__main__":
    unittest.main()
