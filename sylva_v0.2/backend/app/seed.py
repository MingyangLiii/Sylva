from .db import hash_password, write_course

def seed(conn):
    # Seed only once; all accounts are local to this database.
    if conn.execute("SELECT id FROM users WHERE email=?", ("demo@sylva.local",)).fetchone():
        return
    uid = conn.execute(
        "INSERT INTO users(email,name,password_hash,bio) VALUES (?,?,?,?)",
        ("demo@sylva.local", "Sylva 学习者", hash_password("SylvaDemo2026!"), "在知识的森林里慢慢探索。"),
    ).lastrowid
    author = conn.execute(
        "INSERT OR IGNORE INTO users(email,name,password_hash,bio) VALUES (?,?,?,?)",
        ("library@sylva.local", "林间书屋", hash_password(__import__('secrets').token_urlsafe(32)), "书屋示例课程"),
    )
    aid = conn.execute("SELECT id FROM users WHERE email='library@sylva.local'").fetchone()["id"]
    catalog = [
        ("Python 编程入门", "从变量、控制流到函数，用小项目建立编程基础。", "入门", "计算机科学", [
            {"title":"认识 Python 与变量", "content":"## 学习目标\n- 理解变量、基本数据类型和表达式。\n- 能运行第一段 Python 程序。\n\n## 核心知识\nPython 使用变量名引用对象。常见类型包括整数、浮点数、字符串和布尔值。\n\n```python\nname = 'Sylva'\ncount = 3\nprint(f'Hello, {name}! {count}')\n```\n\n## 练习\n创建一个包含姓名、年龄和学习目标的程序，输出一段自我介绍。\n\n## 自测\n字符串 `'7'` 与整数 `7` 有何区别？"},
            {"title":"条件语句与循环", "content":"## 条件分支\n使用 `if`、`elif` 与 `else` 根据条件执行代码。\n\n```python\nfor i in range(5):\n    if i % 2 == 0:\n        print(i)\n```\n\n## 练习\n编写一个程序输出 1 到 100 之间所有偶数，并计算其和。"},
            {"title":"函数与模块", "content":"## 函数\n函数将可复用的逻辑组织在一起。\n\n```python\ndef greet(name):\n    return f'Hello, {name}'\n```\n\n## 模块\n使用 `import` 引入标准库或其他 Python 文件。\n\n## 实践\n编写一个简单的温度转换模块。"},
            {"title":"迷你项目：学习记录", "content":"## 项目目标\n使用列表、函数和循环实现命令行学习记录工具。\n\n1. 添加学习任务。\n2. 展示所有任务。\n3. 标记任务完成。\n\n## 自我评估\n能否将业务逻辑拆分为小函数？能否处理无效输入？"}
        ]),
        ("机器学习基础", "理解监督学习、模型评估和过拟合，构建你的第一个机器学习模型。", "进阶", "人工智能", [
            {"title":"什么是机器学习", "content":"## 核心概念\n机器学习从数据中学习模式。监督学习利用带标签的数据训练模型，例如根据房屋特征预测价格。\n\n## 练习\n列举一个分类任务和一个回归任务，并解释它们的区别。"},
            {"title":"训练集与测试集", "content":"## 数据划分\n训练集用于拟合参数，验证集用于选择模型，测试集用于最终评估。\n\n## 思考\n为什么不能反复根据测试集调整超参数？"},
            {"title":"模型评估与过拟合", "content":"## 评估\n分类可以使用准确率、精确率和召回率，回归可以使用平均绝对误差。\n\n## 过拟合\n训练效果好但测试效果差时，应检查模型复杂度、数据泄漏与样本量。"},
        ]),
        ("高效学习方法", "从学习目标、主动回忆到间隔复习，建立可持续的学习习惯。", "入门", "通识学习", [
            {"title":"设定可衡量的目标", "content":"## 从目标开始\n将模糊目标拆分成可验证的结果。\n\n例如，把“学会数据库”改为“能够设计三张关系表，并完成五条 JOIN 查询”。\n\n## 练习\n写下本周的一个学习目标和验证方式。"},
            {"title":"主动回忆", "content":"## 回忆而非重复阅读\n在不看笔记的情况下解释学过的知识，再对照资料查缺补漏。\n\n## 练习\n列出三个问题，合上课程材料后尝试回答。"},
            {"title":"制定复习计划", "content":"## 间隔复习\n将复习分布在多个时间点，并根据掌握情况调整频率。\n\n## 实践\n为一周的学习安排三个复习时段，每次简要记录仍然困难的知识点。"},
        ]),
    ]
    for title, desc, level, cat, chapters in catalog:
        write_course(conn, aid, title, desc, level, cat, chapters, "manual", public=True)
    write_course(conn, uid, "我的自学笔记", "记录个人学习目标与每周进展。", "入门", "个人学习", [
        {"title":"我的学习计划", "content":"## 本周目标\n- 选择一个想深入了解的主题。\n- 每天记录一个新知识点。\n\n## 学习反思\n今天学到了什么？还有哪些疑问？"}
    ], "manual")
