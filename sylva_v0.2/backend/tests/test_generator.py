"""Exercise the real HTTP adapter with a deterministic local transport, no credentials."""
import asyncio
import json
import os
import unittest
from unittest.mock import patch

import httpx

from app.generator import generate_course


class GeneratorTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        env = patch.dict(os.environ, LLM_BASE_URL="https://model.invalid/v1", LLM_MODEL="test", LLM_API_KEY="")
        env.start()
        self.addCleanup(env.stop)
        self.calls = []
        self.active = self.maximum = 0
        self.broken = None
        self.failures = 0
        self.order = []
        client = httpx.AsyncClient(transport=httpx.MockTransport(self.respond))
        fake = patch("app.generator.httpx.AsyncClient",return_value=client)
        fake.start()
        self.addCleanup(fake.stop)

    async def respond(self, request):
        self.assertEqual(request.url.path, "/v1/chat/completions")
        self.active += 1
        self.maximum = max(self.maximum,self.active)
        messages = json.loads(request.content)["messages"]
        inputs = json.loads(messages[1]["content"])
        self.assertEqual(inputs["goal"], "用案例学会推理")
        n = inputs["chapter_count"]
        if "lesson" in inputs:
            self.assertIn("learning_targets", inputs["lesson"])
            name = inputs["chapter"]["title"]
            stage = "assessment-"+name
            self.order.append(name)
            result = {
                "review":["核对已知条件","尝试寻找一个反例"],
                "assignment":[{"question":f"问题{i}，如何对这个条件进行检验？",
                               "answer":f"思路{i}，逐条核对前提并解释原因。"} for i in range(3)],
            }
        elif "outline" in inputs:
            self.assertEqual(len(inputs["outline"]["chapters"]),n)
            i = inputs["position"]
            stage = f"lesson-{i}"
            result = {
                "summary":f"第{i}章从具体案例出发介绍条件推理。",
                "learning_targets":["能够识别条件","能够构造反例"],
                "points":[{"name":f"知识点{j}","explanation":f"讲解{j}。" + "在做判断之前，需要先检查每一个前提是否成立，接下来再尝试得出结论。",
                           "example":f"例子{j}。我们先记录已知条件，再逐条对照并核查结果。"} for j in (1,2)],
            }
        else:
            stage = "plan"
            result = {"description":"用具体的例子练习推理方法。",
                      "chapters":[{"title":f"主题{i+1}", "focus":"条件推理"} for i in range(n)]}
        self.calls.append(stage)
        if stage == self.broken and self.failures:
            self.failures -= 1
            result["points"][0].pop("example")
        await asyncio.sleep(0.04 if stage=="lesson-1" else 0.001)
        self.active -= 1
        raw = "```json\n" + json.dumps(result,ensure_ascii=False) + "\n```"
        return httpx.Response(200, json={"choices":[{"message":{"content":raw}}]})

    async def test_16_chapters_progress_order_and_cost(self):
        progress = []
        result, mode = await generate_course("逻辑","用案例学会推理","入门",16,
                                            lambda count, _:progress.append(count))
        self.assertEqual(mode,"llm")
        self.assertEqual(len(self.calls),33)
        self.assertEqual(progress,list(range(17)))
        self.assertEqual(self.maximum,2)
        self.assertEqual(self.order[0],"主题2")
        self.assertEqual([ch["title"] for ch in result["chapters"]],[f"主题{i}" for i in range(1,17)])
        self.assertIn("### 例子 2",result["chapters"][0]["content"])
        self.assertIn("### 第 3 题",result["chapters"][-1]["content"])

    async def test_retry_only_bad_section(self):
        self.broken, self.failures = "lesson-1", 1
        result, _ = await generate_course("逻辑","用案例学会推理","入门",2)
        self.assertEqual(len(result["chapters"]),2)
        self.assertEqual(len(self.calls),6)
        self.assertEqual(self.calls.count("lesson-1"),2)

    async def test_never_substitute_offline_course(self):
        self.broken, self.failures = "lesson-2", 2
        with self.assertRaisesRegex(RuntimeError, "第 2 章讲解"):
            await generate_course("逻辑","用案例学会推理","入门",2)
        self.assertEqual(self.calls.count("lesson-2"),2)
        self.assertNotIn("assessment-主题2",self.calls)
