import os
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from app import db as db_module
from app.main import app

class SylvaFlowTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.previous = db_module.DB_PATH
        db_module.DB_PATH = Path(self.temp.name) / "test.db"
        self.env = {k:os.environ.get(k) for k in ("SYLVA_SEED_DEMO","LLM_BASE_URL","LLM_MODEL","SESSION_SECURE")}
        os.environ.update(SYLVA_SEED_DEMO="false", LLM_BASE_URL="", LLM_MODEL="", SESSION_SECURE="false")
        self.client = TestClient(app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None,None,None)
        db_module.DB_PATH = self.previous
        for k,v in self.env.items():
            if v is None: os.environ.pop(k,None)
            else: os.environ[k]=v
        self.temp.cleanup()

    def test_full_course_flow_and_permissions(self):
        c = self.client
        self.assertEqual(c.get("/api/courses/mine").status_code,401)
        self.assertEqual(c.get("/api/courses/public").json()["total"],0)
        login = c.post("/api/auth/register",json={"email":"owner@example.com","name":"Owner","password":"example-password"})
        self.assertEqual(login.status_code,201,login.text)
        self.assertIn("HttpOnly",login.headers["set-cookie"])
        self.assertEqual(c.get("/api/auth/me").json()["name"],"Owner")
        self.assertEqual(c.patch("/api/auth/me",json={"name":"Reader","bio":"Learning"}).json()["name"],"Reader")
        created = c.post("/api/courses",json={"title":"Python","goal":"Learn functions","chapter_count":3})
        self.assertEqual(created.status_code,201,created.text)
        cid = created.json()["id"]
        self.assertEqual(created.json()["generation_mode"],"template")
        detail = c.get(f"/api/courses/{cid}").json()
        self.assertFalse(detail["is_public"])
        self.assertEqual(len(detail["chapters"]),3)
        self.assertEqual(c.get("/api/courses/mine?q=Python&page_size=1").json()["total"],1)
        self.assertEqual(c.get("/api/courses/mine?page=2&page_size=1").json()["items"],[])
        chapter = detail["chapters"][0]["id"]
        self.assertEqual(c.patch(f"/api/courses/{cid}/chapters/{chapter}/progress",json={"completed":True}).status_code,200)
        self.assertEqual(c.get(f"/api/courses/{cid}").json()["completed_count"],1)
        with TestClient(app) as guest:
            self.assertEqual(guest.get(f"/api/courses/{cid}").status_code,404)
            self.assertEqual(guest.patch(f"/api/courses/{cid}/visibility",json={"is_public":True}).status_code,401)
            self.assertEqual(c.patch(f"/api/courses/{cid}/visibility",json={"is_public":True}).status_code,200)
            self.assertEqual(guest.get("/api/courses/public").json()["total"],1)
            self.assertEqual(guest.get(f"/api/courses/{cid}").status_code,200)
            self.assertEqual(guest.post("/api/auth/register",json={"email":"other@example.com","name":"Other","password":"example-password"}).status_code,201)
            self.assertEqual(guest.patch(f"/api/courses/{cid}/visibility",json={"is_public":False}).status_code,404)
            self.assertEqual(guest.get(f"/api/courses/{cid}").json()["completed_count"],0)
            self.assertEqual(guest.patch(f"/api/courses/{cid}/chapters/{chapter}/progress",json={"completed":True}).status_code,200)
            self.assertEqual(c.patch(f"/api/courses/{cid}/visibility",json={"is_public":False}).status_code,200)
            self.assertEqual(guest.get(f"/api/courses/{cid}").status_code,404)
        self.assertEqual(c.post("/api/auth/logout").status_code,200)
        self.assertEqual(c.get("/api/auth/me").status_code,401)
        self.assertEqual(c.post("/api/auth/login",json={"email":"owner@example.com","password":"example-password"}).status_code,200)
        self.assertEqual(c.get("/api/auth/me").json()["name"],"Reader")

    def test_invalid_inputs(self):
        c = self.client
        self.assertEqual(c.post("/api/auth/register",json={"email":"invalid","name":"User","password":"example-password"}).status_code,422)
        data = {"email":"a@example.com","name":"User","password":"example-password"}
        self.assertEqual(c.post("/api/auth/register",json=data).status_code,201)
        self.assertEqual(c.post("/api/auth/register",json=data).status_code,409)
        self.assertEqual(c.post("/api/courses",json={"title":" ","chapter_count":4}).status_code,422)
        self.assertEqual(c.post("/api/courses",json={"title":"Test","chapter_count":9}).status_code,422)

if __name__=="__main__":
    unittest.main()
