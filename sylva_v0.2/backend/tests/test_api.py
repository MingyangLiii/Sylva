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
        self.assertEqual(c.post("/api/courses",json={"title":"Test","chapter_count":17}).status_code,422)

    def register(self, client, name):
        result = client.post("/api/auth/register", json={
            "email": name+"@test.local", "password": "example-password", "name": name,
        })
        self.assertEqual(result.status_code, 201)
        return result.json()["id"]

    def test_background_jobs_and_chapter_layout(self):
        c = self.client
        endpoint = "/api/course-generations"
        self.assertEqual(c.get(endpoint+"/active").status_code, 401)
        self.register(c, "author")
        for count in [1, 17, 3.5]:
            self.assertEqual(c.post(endpoint, json={"title":"课程","chapter_count":count}).status_code, 422)
        for count in [12, 16]:
            task = c.post(endpoint, json={"title": "数学", "chapter_count":count, "goal":"长"*1000})
            self.assertEqual(task.status_code, 202)
            url = endpoint+"/"+task.json()["id"]
            job = c.get(url).json()
            self.assertEqual((job["status"], job["completed"]), ("done", count))
            self.assertIsNone(c.get(endpoint+"/active").json())
            detail = c.get(f"/api/courses/{job['course_id']}").json()
            self.assertEqual(len(detail["chapters"]),count)
            for ch in detail["chapters"]:
                parts = ["## 章节综述","## 学习目标","## 知识点 1","### 例子 1","## 知识点 2",
                         "### 例子 2","## 知识点总结","## 课后练习","## 参考答案与解析"]
                positions = [ch["content"].index(p) for p in parts]
                self.assertEqual(positions,sorted(positions))
        with TestClient(app) as other:
            self.register(other, "visitor")
            self.assertEqual(other.get(url).status_code,404)
        self.assertEqual(c.delete(f"/api/courses/{job['course_id']}").status_code,204)
        self.assertEqual(c.get(url).status_code,404)

    def test_shared_filter_and_permanent_deletion(self):
        c = self.client
        self.register(c, "author")
        ids = [c.post("/api/courses", json={"title": t}).json()["id"] for t in ("甲","乙","丙")]
        shared = "/api/courses/mine?shared_only=true&page_size=1"
        for cid in ids[1:]:
            c.patch(f"/api/courses/{cid}/visibility", json={"is_public":True})
        self.assertEqual(c.get(shared).json()["total"],2)
        self.assertEqual(c.get(shared+"&page=2").json()["items"][0]["id"],ids[1])
        url = f"/api/courses/{ids[-1]}"
        chapter = c.get(url).json()["chapters"][0]["id"]
        progress = f"{url}/chapters/{chapter}/progress"
        with TestClient(app) as other:
            self.assertEqual(other.delete(url).status_code,401)
            self.register(other,"other")
            self.assertEqual(other.get(shared).json()["total"],0)
            self.assertEqual(other.delete(url).status_code,404)
            for client in [c,other]:
                self.assertEqual(client.patch(progress,json={"completed":True}).status_code,200)
            c.patch(url+"/visibility",json={"is_public":False})
            self.assertEqual(c.get(shared).json()["total"],1)
            self.assertEqual(c.get(url).json()["completed_count"],1)
            self.assertEqual(other.get(url).status_code,404)
            c.patch(url+"/visibility",json={"is_public":True})
            self.assertEqual(other.get(url).json()["completed_count"],1)
            self.assertEqual(c.delete(url).status_code,204)
            self.assertEqual(other.get(url).status_code,404)
            self.assertEqual(c.delete(url).status_code,404)
            self.assertEqual(c.get("/api/courses/public").json()["total"],1)
            self.assertEqual(c.get("/api/courses/mine").json()["total"],2)
            with db_module.db() as conn:
                self.assertEqual(conn.execute("SELECT count(*) FROM progress").fetchone()[0],0)
                self.assertEqual(conn.execute("SELECT count(*) FROM chapters WHERE course_id=?", (ids[-1],)).fetchone()[0],0)
            self.assertGreater(c.post("/api/courses",json={"title":"丁"}).json()["id"],ids[-1])
            self.assertEqual(c.get(url).status_code,404)

    def test_no_partial_course_on_failure_or_duplicate_job(self):
        from unittest.mock import patch
        uid = self.register(self.client,"author")
        url = "/api/course-generations"
        payload = {"title":"计算机网络", "chapter_count":16}
        with patch("app.main.generate_course", side_effect=RuntimeError("第 8 章练习失败")):
            task = self.client.post(url, json=payload).json()
        result = self.client.get(url+"/"+task["id"]).json()
        self.assertEqual(result["status"], "failed")
        self.assertIn("第 8 章",result["message"])
        self.assertEqual(self.client.get("/api/courses/mine").json()["total"],0)
        with db_module.db() as conn:
            conn.execute("INSERT INTO generations(id,owner_id,title,total,message) VALUES ('test',?,'T',16,'busy')", (uid,))
        self.assertEqual(self.client.post(url,json=payload).status_code,409)
        self.assertEqual(self.client.get(url+"/active").json()["id"],"test")

if __name__=="__main__":
    unittest.main()
