# 林间书屋 Sylva · MVP v0.2

基于《林间书屋产品功能设计文档 v1.1》搭建的可运行前后端分离项目。用户可以创建自己的自学课程、阅读章节、分享课程以及管理账号。

## 从 v0.1 升级

1. 停止旧版服务，备份 SQLite 数据库和本地配置。解压到新目录，保留原来的 `backend/.env` 与 `frontend/.env.local`。如果已配置这些文件，请跳过下方复制示例配置的命令。
2. 把 `SYLVA_DB` 指向原数据库的绝对路径，或将停机后备份的默认数据库放在新版 `backend/data/sylva.db`。在新版后端重新安装依赖并启动。首次启动自动新增任务表和课程编号记录，旧课程的 Markdown、可见性和进度保留。
3. 在新版前端运行 `npm ci`，然后启动前端。旧课程不会自动重新生成，新的教学结构用于新创建的课程。

## 1. 技术栈

- 前端：Next.js 16（App Router）、React 19、TypeScript、CSS、Lucide、React Markdown
- 后端：FastAPI、Pydantic、Python 标准库 SQLite、HTTPX
- 鉴权：PBKDF2-SHA256 加盐密码哈希，随机会话令牌，HttpOnly/SameSite Cookie；数据库仅储存会话令牌哈希
- 数据：SQLite 持久化，启动时自动建表并可选初始化演示课程
- AI：OpenAI 兼容的 Chat Completions 适配器；未配置模型时为诚实标明的离线模板生成器

## 2. 项目结构

```text
sylva/
├── backend/
│   ├── app/
│   │   ├── main.py       # REST API、鉴权与业务路由
│   │   ├── db.py         # SQLite 数据模型与会话
│   │   ├── seed.py       # 演示账号与示例课程
│   │   ├── generator.py  # 分阶段生成、校验与章节排版
│   │   └── templates.py  # 离线学习模板
│   ├── tests/            # 接口和模型适配器测试
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── app/              # App Router 页面
│   ├── components/       # 导航栏、课程卡片、认证上下文等
│   ├── lib/api.ts        # API 客户端与 Typescript 类型
│   ├── next.config.ts    # 同源 /api 代理
│   ├── package.json
│   ├── package-lock.json
│   └── .env.example
└── verification/         # 可选的浏览器端到端冒烟脚本
```

## 3. 本地运行

建议：Python 3.11+、Node.js 22+、npm。

### 终端 1：后端

```bash
cd sylva_v0.2/backend
python3 -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
cp .env.example .env          # Windows: copy .env.example .env
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- API 文档：http://127.0.0.1:8000/docs
- 健康检测：http://127.0.0.1:8000/api/health

### 终端 2：前端

```bash
cd sylva_v0.2/frontend
npm ci
cp .env.example .env.local
npm run dev
```

打开 http://localhost:3000 。前端通过 Next.js rewrites 把同源 `/api/*` 请求转发到 FastAPI，因此不需要浏览器跨域访问后端。

默认演示账号（也可在登录页点击体验示例账号）：
- 邮箱：`demo@sylva.local`
- 密码：`SylvaDemo2026!`

也可以直接注册新的本地账号。默认已有 3 门公共课程和 1 门私有演示课程。

## 4. 页面与需求对应

| 功能设计 v1.1 | 页面路径 | 本版实现 |
|---|---|---|
| 网站主页 | / | 学习主题输入、课程入口、公共课程推荐 |
| 登录页 | /login | 注册、登录、示例账号 |
| 公共空间 | /public | 公开课程分页、搜索、点击阅读、分享个人课程 |
| 个人空间 | /personal | 私有/已公开课程分页、搜索、创建、分享、取消分享和永久删除 |
| 课程页 | /courses/[id] | 左侧章节目录、右侧 Markdown 材料、切换章节、进度记录 |
| 个人中心 | /profile | 查看已分享课程、撤回分享、修改资料、退出登录 |
| 创建课程（子页） | /courses/new | 主题、目标、难度、章节数、分类、后台生成和进度 |

视觉设计采用独立的浅色界面、低饱和森林绿、简洁的侧边导航和卡片，不直接复刻 ChatGPT 或 Canvas 的品牌与界面。

## 5. 接入真实 LLM

在 `backend/.env` 设置以下变量后重新启动后端：

```dotenv
LLM_BASE_URL=https://your-provider.example/v1
LLM_API_KEY=your-api-key
LLM_MODEL=your-model-name
```

LLM_BASE_URL 为支持 Chat Completions 的服务 API 根路径（通常以 /v1 结尾），后端会追加 /chat/completions。只有部署者配置密钥，前端不会获取密钥。若使用不需要密钥的本地兼容模型，可将 LLM_API_KEY 留空。

### 生成流程与教学设计

创建页可选 2–8、12、16 章，默认 4 章。后端允许 2–16 范围内的整数。模型模式按以下顺序工作。

1. **全课规划**。根据主题、难度、目标确定学习路径和每章的核心问题，校验章数与标题是否重复。
2. **逐章讲解**。模型参考全课大纲撰写章节综述、2–4 个可检验的学习目标和 2–4 组知识点与例子。同一知识点的讲解和例子始终相邻，示范从完整解题逐渐过渡到独立练习。
3. **复习和练习**。将实际讲解作为下一次请求的输入，生成总结、回忆题、应用题和迁移题。读者先尝试作答，再展开参考答案与解析。切换章节时答案重新折叠。
4. **校验和保存**。每阶段独立校验 JSON 结构、非空字段与数量。格式不合格、超时或临时服务错误时，仅重试该阶段一次。每门课最多并发处理两章，按大纲顺序保存，全部通过后一次性写入数据库。失败时不会写入半门课或切换成模板。

无重试时，N 章需要 1 + 2N 次模型请求。12 章需要 25 次，16 章需要 33 次。用量和耗时随模型和输出长度变化。校验不能保证知识准确性，发布前请核实讲解、计算和答案。

两个模型配置均为空时，默认使用离线学习模板。模板以通用案例演示如何自学，无法针对任意主题提供专门的学科讲解。只配置其中一个变量会导致生成失败。

### 生成进度

创建页提交后台任务后每两秒检查进度。离开页面后后端继续运行，回到创建页可查看正在进行的任务。每个账号同一时间只能启动一个后台生成任务。成功时进入课程，离开过页面时也可在个人空间找到成品。

任务运行在 FastAPI 进程内，服务器重启会中断生成，不支持断点续写。若 15 分钟无进度更新，下次查询或提交时将任务标为失败。已结束的任务记录保留约 24 小时后随请求清理，已保存的课程不受影响。

## 6. API 概览

| Method | Endpoint | 权限 |
|---|---|---|
| GET | /api/health | 公开 |
| POST | /api/auth/register | 公开 |
| POST | /api/auth/login | 公开 |
| POST | /api/auth/logout | 会话 |
| GET/PATCH | /api/auth/me | 已登录 |
| GET | /api/courses/public?page=1&page_size=9&q=关键词 | 公开 |
| GET | /api/courses/mine?page=1&page_size=9&q=关键词 | 已登录 |
| GET | /api/courses/mine?shared_only=true&page=1&page_size=6 | 仅本人已分享课程 |
| POST | /api/course-generations | 已登录，返回 202 和任务信息 |
| GET | /api/course-generations/active | 本人正在进行的任务或 null |
| GET | /api/course-generations/{job_id} | 仅任务所有者 |
| POST | /api/courses | 已登录，保留同步接口，长任务建议使用后台接口 |
| DELETE | /api/courses/{course_id} | 仅课程所有者，成功返回 204 |
| GET | /api/courses/{course_id} | 公开课程或所有者 |
| PATCH | /api/courses/{course_id}/visibility | 所有者 |
| PATCH | /api/courses/{course_id}/chapters/{chapter_id}/progress | 已登录且可访问课程 |

### 撤回分享与删除课程

| 操作 | 入口 | 后果 |
|---|---|---|
| 撤回分享 | 个人中心 → 已分享的课程 → 撤回分享 | 课程设为私密，其他用户无法再次读取，所有进度保留。之后可重新分享。 |
| 永久删除 | 个人空间 → 课程卡片 → 删除 → 确认删除 | 删除课程、章节和所有读者的进度，公开课程同时从公共空间移除。无法撤销。 |

公开课程和个人课程使用同一条数据库记录。撤回无法清除其他人此前已经打开或复制的内容。

数据库关系：`users 1:N courses`、`courses 1:N chapters`、`users N:M chapters`（progress）、`users 1:N sessions`。SQLite 使用外键约束。默认数据文件是 `backend/data/sylva.db`；删除该文件会清空数据，请先备份。

## 7. 测试与构建

```bash
# 后端
cd sylva/backend
python -m unittest discover -s tests -v

# 前端
cd ../frontend
npm run typecheck
npm run build
npm run start
```

可选浏览器测试：安装 Python playwright 与本地 Chromium；在两个服务运行时从项目根目录执行 `CHROMIUM_PATH=/path/to/chromium python verification/browser_smoke.py`。测试会修改演示数据库并创建课程，建议使用单独测试数据库。

## 8. MVP 边界与后续开发

- 当前使用 SQLite 与同步数据库访问，适合本地原型；后续迁移 PostgreSQL/SQLAlchemy、Alembic。
- 课程支持创建、分享、阅读和进度，不含章节编辑器、文件上传、RAG、教学对话或评测系统。
- 真实 LLM 适配需要有效的模型端点、密钥与模型名；默认可在无密钥环境下运行。
- 演示账号包含已知密码，只适用于开发。正式部署务必使用新数据库，并设 `SYLVA_SEED_DEMO=false`、`SESSION_SECURE=true`，配置 HTTPS、CSRF 防护、速率限制、邮件验证、安全审计和密码找回等。
- 当前没有正式上线部署、队列任务、监控及生产级安全审核。

## 9. v0.2 验证记录

- 8 项后端测试覆盖 12/16 章、输入边界、后台任务与权限、撤回、级联删除、顺序、失败和局部重试。
- 使用模拟 Chat Completions 响应完成 16 章共 33 次请求，未接入付费模型做教学质量评测。
- 以 v0.1 测试库验证自动升级、重复启动、旧进度与新建 12 章课程。
- 前端通过 TypeScript 检查和生产构建。Chromium 测试覆盖创建、阅读、展开解析、进度、公开分享、个人中心撤回、取消删除、确认删除和移动端导航。
