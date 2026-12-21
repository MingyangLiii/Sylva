import logging
import secrets
import os
import re
import sqlite3
import time
from contextlib import asynccontextmanager
from typing import Annotated

from dotenv import load_dotenv
load_dotenv()

from fastapi import BackgroundTasks, Cookie, Depends, FastAPI, HTTPException, Query, Response
from pydantic import BaseModel, Field, StringConstraints
from .db import db, hash_password, initialize, new_session, token_hash, verify_password, SESSION_TTL, write_course
from .generator import MAX_CHAPTERS, generate_course

@asynccontextmanager
async def lifespan(app):
    initialize()
    yield

app = FastAPI(title="Sylva 林间书屋 API", version="0.2.0", lifespan=lifespan)

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Email = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=254)]

class Credentials(BaseModel):
    email: Email
    password: str = Field(min_length=8, max_length=128)

class Register(Credentials):
    name: Name

class Profile(BaseModel):
    name: Name
    bio: str = Field(default="", max_length=400)

class CourseCreate(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    goal: str = Field(default="", max_length=1000)
    level: str = Field(default="入门", pattern="^(入门|进阶|高级)$")
    category: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)] = "个人学习"
    chapter_count: int = Field(default=4, ge=2, le=MAX_CHAPTERS, strict=True)

class Visibility(BaseModel):
    is_public: bool

class ProgressUpdate(BaseModel):
    completed: bool

def public_user(row):
    return {k: row[k] for k in ("id", "email", "name", "bio")}

def optional_user(sylva_session: Annotated[str | None, Cookie()] = None):
    if not sylva_session:
        return None
    with db() as conn:
        row = conn.execute(
            """SELECT u.* FROM users u JOIN sessions s ON u.id=s.user_id
               WHERE s.token_hash=? AND s.expires_at>?""",
            (token_hash(sylva_session), int(time.time())),
        ).fetchone()
    return public_user(row) if row else None

def require_user(user=Depends(optional_user)):
    if not user:
        raise HTTPException(401, "请先登录。")
    return user

def set_session(response, token):
    response.set_cookie(
        "sylva_session", token, max_age=SESSION_TTL, httponly=True,
        secure=os.environ.get("SESSION_SECURE", "false").lower() == "true",
        samesite="lax", path="/",
    )

@app.get("/api/health")
def health():
    return {"status":"ok", "demo_enabled":os.environ.get("SYLVA_SEED_DEMO","true").lower()=="true", "generation_mode":"llm" if os.environ.get("LLM_BASE_URL") and os.environ.get("LLM_MODEL") else "template"}

@app.post("/api/auth/register", status_code=201)
def register(data: Register, response: Response):
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", data.email):
        raise HTTPException(422, "请输入有效的邮箱地址。")
    try:
        with db() as conn:
            uid = conn.execute(
                "INSERT INTO users(email,name,password_hash) VALUES (?,?,?)",
                (data.email, data.name, hash_password(data.password)),
            ).lastrowid
            user = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            token = new_session(conn, uid)
    except sqlite3.IntegrityError:
        raise HTTPException(409, "该邮箱已经注册。")
    set_session(response, token)
    return public_user(user)

@app.post("/api/auth/login")
def login(data: Credentials, response: Response):
    with db() as conn:
        user = conn.execute("SELECT * FROM users WHERE email=?", (data.email,)).fetchone()
        if not user or not verify_password(data.password, user["password_hash"]):
            raise HTTPException(401, "邮箱或密码不正确。")
        token = new_session(conn, user["id"])
    set_session(response, token)
    return public_user(user)

@app.post("/api/auth/logout")
def logout(response: Response, sylva_session: Annotated[str | None, Cookie()] = None):
    if sylva_session:
        with db() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash(sylva_session),))
    response.delete_cookie("sylva_session", path="/")
    return {"ok":True}

@app.get("/api/auth/me")
def me(user=Depends(require_user)):
    return user

@app.patch("/api/auth/me")
def profile(data: Profile, user=Depends(require_user)):
    with db() as conn:
        conn.execute("UPDATE users SET name=?,bio=? WHERE id=?", (data.name, data.bio.strip(), user["id"]))
        return public_user(conn.execute("SELECT * FROM users WHERE id=?", (user["id"],)).fetchone())

COURSE_SELECT = """SELECT c.*,u.name AS author,
    (SELECT COUNT(*) FROM chapters ch WHERE ch.course_id=c.id) AS chapter_count,
    (SELECT COUNT(*) FROM progress p JOIN chapters ch ON p.chapter_id=ch.id
      WHERE ch.course_id=c.id AND p.user_id=?) AS completed_count
    FROM courses c JOIN users u ON u.id=c.owner_id"""

def serialize_course(row):
    result = dict(row)
    result["is_public"] = bool(result["is_public"])
    return result

def list_courses(scope, page, page_size, search, user):
    uid = user["id"] if user else -1
    where = "c.is_public=1" if scope == "public" else "c.owner_id=?"
    args = [] if scope == "public" else [uid]
    if scope == "shared":
        where += " AND c.is_public=1"
    if search:
        where += " AND (c.title LIKE ? OR c.description LIKE ? OR c.category LIKE ?)"
        args += [f"%{search}%"] * 3
    with db() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM courses c WHERE {where}", args).fetchone()[0]
        rows = conn.execute(
            f"{COURSE_SELECT} WHERE {where} ORDER BY c.id DESC LIMIT ? OFFSET ?",
            [uid, *args, page_size, (page-1)*page_size],
        ).fetchall()
    return {"items":[serialize_course(r) for r in rows], "total":total, "page":page, "page_size":page_size}

@app.get("/api/courses/public")
def public_courses(page: int=Query(1,ge=1), page_size: int=Query(9,ge=1,le=50), q: str=Query("",max_length=100), user=Depends(optional_user)):
    return list_courses("public",page,page_size,q.strip(),user)

@app.get("/api/courses/mine")
def my_courses(shared_only: bool=False, page: int=Query(1,ge=1), page_size: int=Query(9,ge=1,le=50), q: str=Query("",max_length=100), user=Depends(require_user)):
    return list_courses("shared" if shared_only else "mine",page,page_size,q.strip(),user)

def store_course(conn, uid, data, generated, mode):
    return write_course(conn, uid, data.title, generated["description"], data.level,
                        data.category, generated["chapters"], mode)


def expire_jobs(conn):
    now = int(time.time())
    conn.execute("""UPDATE generations SET status='failed', message='生成中断，请重新提交。'
                    WHERE status='running' AND updated_at < ?""", (now - 900,))
    conn.execute("DELETE FROM generations WHERE status!='running' AND updated_at < ?", (now - 86400,))


def job_for(conn, uid, job_id=None):
    where, args = ("id=?", [job_id]) if job_id else ("status='running'", [])
    row = conn.execute(f"""SELECT id,title,status,completed,total,message,course_id
                          FROM generations WHERE owner_id=? AND {where}""", [uid, *args]).fetchone()
    return dict(row) if row else None


async def run_job(job_id, uid, data):
    def report(count, message):
        with db() as conn:
            updated = conn.execute("""UPDATE generations SET completed=?,message=?,updated_at=?
                                      WHERE id=? AND status='running'""",
                                   (count, message, int(time.time()), job_id))
            if not updated.rowcount:
                raise RuntimeError("生成任务已结束。")

    try:
        generated, mode = await generate_course(data.title, data.goal, data.level, data.chapter_count, report)
        with db() as conn:
            conn.execute("BEGIN IMMEDIATE")
            job = job_for(conn, uid, job_id)
            if not job or job["status"] != "running":
                return
            cid = store_course(conn, uid, data, generated, mode)
            conn.execute("""UPDATE generations SET status='done',completed=total,message='生成完成',
                            course_id=?,updated_at=? WHERE id=?""", (cid, int(time.time()), job_id))
    except Exception as exc:
        message = "课程生成失败，请稍后重试。"
        if isinstance(exc, RuntimeError) or type(exc) is ValueError:
            message = str(exc)
        else:
            logging.exception("Generation failed for job %s", job_id)
        with db() as conn:
            conn.execute("""UPDATE generations SET status='failed',message=?,updated_at=?
                            WHERE id=? AND status='running'""", (message, int(time.time()), job_id))


@app.post("/api/course-generations", status_code=202)
def start_generation(data: CourseCreate, tasks: BackgroundTasks, user=Depends(require_user)):
    uid = user["id"]
    with db() as conn:
        expire_jobs(conn)
        if job_for(conn, uid):
            raise HTTPException(409, "已有课程正在生成，请刷新页面查看进度。")
        job_id = secrets.token_hex(16)
        conn.execute("""INSERT INTO generations(id,owner_id,title,total,message)
                        VALUES (?,?,?,?,?)""", (job_id, uid, data.title, data.chapter_count, "正在规划全课大纲"))
        tasks.add_task(run_job, job_id, uid, data)
        return job_for(conn, uid, job_id)


@app.get("/api/course-generations/{job_id}")
def generation_status(job_id: str, user=Depends(require_user)):
    with db() as conn:
        expire_jobs(conn)
        if job_id == "active":
            return job_for(conn, user["id"])
        job = job_for(conn, user["id"], job_id)
        if not job:
            raise HTTPException(404, "生成任务不存在或已过期，请查看个人空间。")
        return job


@app.post("/api/courses", status_code=201)
async def create_course(data: CourseCreate, user=Depends(require_user)):
    try:
        generated, mode = await generate_course(data.title, data.goal, data.level, data.chapter_count)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(502, str(exc))
    with db() as conn:
        cid = store_course(conn, user["id"], data, generated, mode)
    return {"id":cid, "generation_mode":mode}

def get_accessible_course(conn, cid, user):
    uid = user["id"] if user else -1
    row = conn.execute(COURSE_SELECT + " WHERE c.id=?", (uid,cid)).fetchone()
    if not row or (row["owner_id"] != uid and not row["is_public"]):
        raise HTTPException(404, "课程不存在或没有访问权限。")
    return row

@app.get("/api/courses/{course_id}")
def course_detail(course_id: int, user=Depends(optional_user)):
    with db() as conn:
        row = get_accessible_course(conn,course_id,user)
        uid = user["id"] if user else -1
        chapters = conn.execute(
            """SELECT ch.*, EXISTS(SELECT 1 FROM progress p WHERE p.chapter_id=ch.id AND p.user_id=?) AS completed
               FROM chapters ch WHERE ch.course_id=? ORDER BY position""",(uid,course_id)
        ).fetchall()
        result = serialize_course(row)
        result["chapters"] = [{**dict(ch), "completed":bool(ch["completed"])} for ch in chapters]
        return result

@app.delete("/api/courses/{course_id}", status_code=204)
def delete_course(course_id: int, user=Depends(require_user)):
    with db() as conn:
        deleted = conn.execute("DELETE FROM courses WHERE id=? AND owner_id=?", (course_id, user["id"]))
        if not deleted.rowcount:
            raise HTTPException(404, "课程不存在或没有访问权限。")
    return Response(status_code=204)


@app.patch("/api/courses/{course_id}/visibility")
def set_visibility(course_id: int, data: Visibility, user=Depends(require_user)):
    with db() as conn:
        updated = conn.execute("UPDATE courses SET is_public=? WHERE id=? AND owner_id=?",
                               (int(data.is_public), course_id, user["id"]))
        if not updated.rowcount:
            raise HTTPException(404, "课程不存在或没有访问权限。")
    return {"is_public":data.is_public}

@app.patch("/api/courses/{course_id}/chapters/{chapter_id}/progress")
def update_progress(course_id: int, chapter_id: int, data: ProgressUpdate, user=Depends(require_user)):
    with db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        get_accessible_course(conn,course_id,user)
        if not conn.execute("SELECT 1 FROM chapters WHERE id=? AND course_id=?", (chapter_id,course_id)).fetchone():
            raise HTTPException(404,"章节不存在。")
        if data.completed:
            conn.execute("INSERT OR IGNORE INTO progress VALUES (?,?)", (user["id"],chapter_id))
        else:
            conn.execute("DELETE FROM progress WHERE user_id=? AND chapter_id=?", (user["id"],chapter_id))
    return {"completed":data.completed}
