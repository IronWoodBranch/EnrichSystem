# 我的学习进度

每次回来先看这一页。它记录你自己的阅读进度，不替代 [LEARNING_GUIDE.md](LEARNING_GUIDE.md)。

学习分支：`feature/lifeagent-v0.1`  
目标：顺着一次日记请求，读懂 LifeAgent V0.1 是怎么工作的。  
原则：先读调用链，再考虑改代码。学习分支保持可对照；新功能开发走另一条分支。

## 当前结论

`web/main.tsx` 的逻辑已经读过。返回的 HTML 不用再逐行精读，只要对照页面区块，知道每个按钮会调用哪个接口。

下一步读后端入口：

1. `src/lifeagent/main.py` 的 `create_app.record`
2. `src/lifeagent/schemas.py` 的 `Input`

读的时候盯住：前端 `POST /api/entries` 进来之后，原文何时入库，模型何时被调用。

## 已完成

- [x] 切到学习分支 `feature/lifeagent-v0.1`
- [x] 读过 `docs/ARCHITECTURE.md`，并拆开第 2 步：`main.record`、事务外提取、`Ollama.chat`、`/api/show`、`/api/chat`、`messages`、`Extraction` JSON Schema
- [x] 读过 `docs/DECISIONS.md`
- [x] 开始读 `web/main.tsx`：类型、`api`、`App` 状态、`useEffect`、`run`、`reload`、`open`、`change`
- [x] 在 `web/main.tsx` 里留下自己的注释，方便回头看

## 进行中

- [ ] 扫一遍 `web/main.tsx` 的返回页面，只做对照，不逐行抠标签

对照这 5 块即可：

1. 顶部：日期、日/周切换
2. 记一笔 / 核对提取结果：第一个 `onSubmit` 发 `POST /api/entries`，第二个 `onSubmit` 发 `PUT /api/entries/{id}`
3. 生活记录列表：打开、删除、分页
4. 时间概览：展示 `stats`，按钮发 `POST /api/feedback`
5. 每周目标：`PUT /api/goals`、`DELETE /api/goals/{category}`

看完后应能回答：

- 点“保存并提取”时，前端传了什么？
- 确认保存时，前端传了什么？
- 统计数字是前端算的，还是后端返回的？

## 下一步阅读顺序

按一次请求往下走。每步只读列出的位置。

1. [ ] 扫完 `web/main.tsx` 页面对照
2. [ ] `src/lifeagent/main.py` 的 `record`，`src/lifeagent/schemas.py` 的 `Input`
3. [ ] `src/lifeagent/main.py` 的 `record` 两次事务，`src/lifeagent/db.py` 的 `entries`
4. [ ] `src/lifeagent/ai.py` 的 `extract`、`messages`
5. [ ] `src/lifeagent/ai.py` 的 `generate`，`src/lifeagent/schemas.py` 的 `Extraction`、`Activity`
6. [ ] `src/lifeagent/config.py`，`src/lifeagent/llm.py` 的 `Ollama.__init__`、`Ollama.chat`
7. [ ] `generate` 如何解析模型返回，并用 `Extraction.model_validate_json` 校验
8. [ ] 回到 `web/main.tsx` 的 `open`、`change`，对照确认前的可编辑副本
9. [ ] `web/main.tsx` 第二个 `onSubmit`，`main.py` 的 `confirm`，`schemas.py` 的 `Revision`
10. [ ] `reload` / `useEffect`，`main.py` 的 `stats`、`history`，`stats.py` 的 `summarize`
11. [ ] 反馈按钮，`main.py` 的 `feedback`，`ai.py` 的 `feedback`，`Advice.check_focus`

更细的原说明见 [LEARNING_GUIDE.md](LEARNING_GUIDE.md)。

## 每次学习怎么收尾

学完一步后，只改本文件这三处：

1. 把对应项勾上
2. 在“当前结论”里写一句：这一步你看懂了什么
3. 在“下一步”里只留一个马上要打开的文件

不要把私人日记、数据库原文、模型原始响应写进这个文件。

## 新功能需求，先不在学习分支实现

这些已经讨论过，开发时另开分支：

- 阅读书单：见当时整理的需求；书单分钟不并进日记阅读统计
- 健身训练记录：每次只记日期、类型、时长、备注；运动统计只按训练记录计算

当前先继续读 V0.1。功能开发等调用链读完、并且你明确要求开工时再开始。

## 会话记录

### 2026-12-17

- 从架构文档第 2 步开始，理解了“先存原文，再在事务外提取”。
- 读完 `web/main.tsx` 的逻辑部分。
- 页面 HTML 还没对照完。
- 下一步：扫页面结构，然后读 `main.py` 的 `record`。
