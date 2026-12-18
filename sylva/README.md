# 林间书屋 Sylva · MVP v0.1

基于《林间书屋产品功能设计文档 v1.1》搭建的可运行前后端分离项目。用户可以创建自己的自学课程、阅读章节、分享课程以及管理账号。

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
│   │   └── generator.py  # LLM 与离线生成适配
│   ├── tests/test_api.py # 后端自动化测试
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
cd sylva/backend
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
cd sylva/frontend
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
| 个人空间 | /personal | 私有/已公开课程分页、搜索、创建、分享与取消分享 |
| 课程页 | /courses/[id] | 左侧章节目录、右侧 Markdown 材料、切换章节、进度记录 |
| 个人中心 | /profile | 修改昵称/个人简介、退出登录 |
| 创建课程（子页） | /courses/new | 主题、目标、难度、章节数、分类、生成 |

视觉设计采用独立的浅色界面、低饱和森林绿、简洁的侧边导航和卡片，不直接复刻 ChatGPT 或 Canvas 的品牌与界面。

## 5. 接入真实 LLM

在 `backend/.env` 设置以下变量后重新启动后端：

```dotenv
LLM_BASE_URL=https://your-provider.example/v1
LLM_API_KEY=your-api-key
LLM_MODEL=your-model-name
```

LLM_BASE_URL 为支持 Chat Completions 的服务 API 根路径（通常以 /v1 结尾），后端会追加 /chat/completions。只有部署者配置密钥，前端不会获取密钥。若使用不需要密钥的本地兼容模型，可将 LLM_API_KEY 留空。

生成流程：用户输入 → FastAPI 校验 → 生成器请求模型 → 校验 JSON 章节数量及内容 → 写入 SQLite → 跳转阅读。
离线模式不调用模型，仅创建模板框架；如果已配置模型但调用失败，显式报错而不会偷偷降级。真实生成内容需要用户核实。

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
| POST | /api/courses | 已登录 |
| GET | /api/courses/{course_id} | 公开课程或所有者 |
| PATCH | /api/courses/{course_id}/visibility | 所有者 |
| PATCH | /api/courses/{course_id}/chapters/{chapter_id}/progress | 已登录且可访问课程 |

课程默认私有，分享后才进入公共空间，取消分享后其他用户不可访问。课程阅读进度按用户独立保存。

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
- 课程支持创建、分享、阅读和进度，不含章节编辑器、课程删除、文件上传、RAG、教学对话或评测系统。
- 真实 LLM 适配需要有效的模型端点、密钥与模型名；默认可在无密钥环境下运行。
- 演示账号包含已知密码，只适用于开发。正式部署务必使用新数据库，并设 `SYLVA_SEED_DEMO=false`、`SESSION_SECURE=true`，配置 HTTPS、CSRF 防护、速率限制、邮件验证、安全审计和密码找回等。
- 当前没有正式上线部署、队列任务、监控及生产级安全审核。

## 9. 本版验证记录

- FastAPI unittest：完整用户/课程流程以及无效输入与权限检查通过。
- Next.js：TypeScript typecheck 通过，生产构建通过。
- 实际 HTTP：通过 Next.js 的 /api 代理登录、读取会话、访问私有课程和退出登录均通过。
- Chromium 浏览器：桌面端从首页登录→创建课程→阅读→标记进度→分享→公共空间→个人中心保存→退出；移动端首页及折叠导航、章节切换通过。
- LLM 服务未使用真实 API Key 联调；已完成适配器代码，默认离线模式实测通过。
