# 林间书屋 Sylva
---
### 项目介绍


### 后端安装/启动
安装及第一次启动：
```
cd sylva/backend

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

cp .env.example .env

uvicorn app.main:app --reload --port 8000
```

后续启动：
```
cd sylva/backend
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```


### 前端安装/启动
安装及第一次启动：
```
cd sylva/frontend
npm ci

cp .env.example .env.local

npm run dev
```

后续启动：
```
cd sylva/frontend
cp .env.example .env.local
npm run dev
```

打开 http://localhost:3000 

### API文档
http://127.0.0.1:8000/docs


### LLM配置
在 backend/.env 中配置：
```
LLM_BASE_URL=https://your-provider.example/v1
LLM_API_KEY=your-api-key
LLM_MODEL=your-model-name
```