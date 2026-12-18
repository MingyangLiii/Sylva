"""Course generation adapter. Offline mode never pretends to call an LLM."""
import json
import os
import httpx

def offline_course(title, goal, level, count):
    focus = ["基础概念", "核心原理", "实践方法", "典型案例", "常见问题", "综合应用", "复习与自测", "迁移与拓展"]
    chapters = []
    for i in range(count):
        item = focus[i] if i < len(focus) else f"专题探索 {i+1}"
        chapters.append({
            "title": f"{item}：{title}",
            "content": f"## 学习目标\n围绕「{title}」的{item}开展学习。\n\n## 学习任务\n1. 使用教材或可信的参考资料整理与{item}相关的概念。\n2. 写下一个例子并解释其含义。\n3. 结合自己的目标：{goal or '建立系统的知识框架'}，设计一项小练习。\n\n## 自测与反思\n- 我能否用自己的语言解释本章主题？\n- 哪些知识仍然需要进一步查证？\n\n> 此内容为离线课程模板，尚未由 LLM 生成详细讲解。",
        })
    return {"description": goal or f"围绕{title}创建的{level}自学课程框架。", "chapters": chapters}, "template"

async def generate_course(title, goal, level, count):
    base_url = os.environ.get("LLM_BASE_URL", "").strip()
    model = os.environ.get("LLM_MODEL", "").strip()
    api_key = os.environ.get("LLM_API_KEY", "").strip()
    if not base_url and not model:
        return offline_course(title, goal, level, count)
    if not base_url or not model:
        raise ValueError("LLM_BASE_URL 和 LLM_MODEL 必须同时配置。")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    messages = [
        {"role":"system","content":"你是自学课程设计师。生成可直接阅读的中文课程，包括明确学习目标、详细知识讲解、例子、练习与自测。只返回合法 JSON 对象：{\"description\":\"...\",\"chapters\":[{\"title\":\"...\",\"content\":\"Markdown 课程材料\"}]}。禁止编造引用或链接。按指定数量生成章节。"},
        {"role":"user","content":json.dumps({"topic":title,"goal":goal,"level":level,"chapter_count":count},ensure_ascii=False)},
    ]
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(base_url.rstrip("/") + "/chat/completions", headers=headers, json={"model":model,"messages":messages})
            response.raise_for_status()
        raw = response.json()["choices"][0]["message"]["content"].strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1].rsplit("```", 1)[0].strip()
        data = json.loads(raw)
        if not isinstance(data, dict) or not isinstance(data.get("description"), str) or not data["description"].strip():
            raise ValueError("Invalid description")
        chapters = data["chapters"]
        if not isinstance(chapters, list) or len(chapters) != count:
            raise ValueError("Wrong chapter count")
        for ch in chapters:
            if not isinstance(ch, dict) or not all(isinstance(ch.get(k), str) and ch[k].strip() for k in ("title","content")):
                raise ValueError("Invalid chapter")
        return {"description": data["description"][:1000], "chapters":[{"title":ch["title"][:200],"content":ch["content"][:40000]} for ch in chapters]}, "llm"
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
        raise RuntimeError("LLM 课程生成失败，请检查模型配置或稍后重试。") from exc
