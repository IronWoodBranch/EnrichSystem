# 从一次记录读懂 LifeAgent

先按 [README](../README.md) 启动。使用虚构数据，在浏览器开发者工具的 Network 面板观察请求。下文 Python 文件均相对 src/lifeagent，测试从仓库根目录运行。每次只改一个模块，先写能复现问题的测试，再比较修改前后的结果。

## 推荐源码阅读顺序

先用虚构输入“读书二十分钟，散步了一会儿”跟一次请求。确认前把阅读改为 25 分钟，散步时长保持空白。下表路径相对仓库根目录，行号对应书单分支。下表日记路由函数都定义在 `create_app()` 内。原文会在调用模型前入库，生成反馈则需要用户单独点击。

| 顺序 | 具体位置 | 跟踪的职责与数据 |
| --- | --- | --- |
| 1 | `web/main.tsx:621` 的 `createRoot`、`root.render` → `App`（57 行） | 先通过 `api<Config>` 获取配置。建议先在 **194 行的第一个 onSubmit** 打断点，观察 `run` 调用 `api<Entry>`，再看 `web/api.ts` 的 `api<T>` 如何用 fetch 提交 text、day。 |
| 2 | `src/lifeagent/main.py:45` 的 `create_app.record`，`src/lifeagent/schemas.py` 的 `Input` | FastAPI 把 POST /api/entries 的 JSON 校验为 Input。查看日期与原文长度约束。 |
| 3 | `src/lifeagent/main.py` 的 `record`，`src/lifeagent/db.py` 的 `create_database_engine`、`entries` | 这里承担应用服务的编排职责。第一个 db.begin 写入原文、空数组与 pending 状态，提交后再请求模型。项目没有额外的 Service 类。 |
| 4 | `src/lifeagent/ai.py` 的 `extract` → `messages` | 提取服务把规则放入 system 消息，把 Input 的 JSON 放入 user 消息。观察如何要求未知时长返回 null。 |
| 5 | `src/lifeagent/ai.py` 的 `generate`，`src/lifeagent/schemas.py` 的 `Extraction`、`Activity` | Structured Output 的第一步由 Extraction.model_json_schema() 生成约束。对比 Activity.minutes 的整数和 null 两种类型。 |
| 6 | `src/lifeagent/config.py` 的 `Settings`、`get_settings`，`src/lifeagent/llm.py` 的 `Ollama.__init__`、`Ollama.chat` | create_app 启动时选择客户端。chat 先请求 /api/show 检查远程别名，再把 schema 作为 format 发送到 /api/chat。显式演示配置才走 MockClient.chat。 |
| 7 | `src/lifeagent/ai.py` 的 `generate` → `src/lifeagent/schemas.py` 的 `Extraction.model_validate_json` | json.loads 解开响应外层，Pydantic 再校验 message.content。检查 result 和 trace 的原始正文、错误与耗时。 |
| 8 | `src/lifeagent/main.py` 的 `record` → `web/main.tsx` 的 `App.open`、`change` | 第二个事务保存提取结果和 trace，版本更新为 1。前端展示可编辑副本，失败时允许人工补录，此时统计仍不包含这条日记。 |
| 9 | `web/main.tsx:224` 的第二个 `onSubmit` → `src/lifeagent/main.py:97` 的 `confirm` → `src/lifeagent/schemas.py` 的 `Revision` | PUT /api/entries/{key} 先校验修订内容，再按 id 与版本更新 entries 并标记 confirmed。重复提交旧版本应收到 409。 |
| 10 | `web/main.tsx` 的 `reload`、`useEffect` → `src/lifeagent/main.py` 的 `stats`、`history` → `src/lifeagent/stats.py` 的 `summarize` | GET /api/stats 读取已确认活动并计算日周统计及周目标。随后 GET /api/entries 刷新列表。空库应显示 25 已知分钟和 1 项未知。 |
| 11 | `web/main.tsx:478` 的反馈按钮 → `src/lifeagent/main.py:173` 的 `feedback` → `src/lifeagent/ai.py` 的 `feedback`、`generate` → `src/lifeagent/schemas.py` 的 `Advice.check_focus` | POST /api/feedback 重新计算 facts，模型只接收汇总。校验关注类别后把快照与 trace 写入 db.py 的 reports。App 用 reply 更新展示，数字来自 facts。 |

## 最值得亲自重构的五个模块

建议每次只选一项，先用现有测试固定行为。以下均为学习练习，未改变交付代码。

1. **结构化提取**（`src/lifeagent/ai.py`、`schemas.py`）。给时长增加原文依据并验证，研究为什么类型正确的数字仍可能是编造的。用未知时长和含多个数字的句子做回归。
2. **模型传输**（`src/lifeagent/llm.py`）。分别控制连接和读取超时，比较服务离线与推理缓慢的行为。学习在替换客户端时保持隐私边界与错误契约。
3. **确认与事务**（`src/lifeagent/main.py`、`db.py`）。把 record 和 confirm 的事务逻辑抽成可独立测试的函数，复现模型等待期间用户已经编辑的情况。理解短事务、乐观并发和失败恢复。
4. **统计计算**（`src/lifeagent/stats.py`）。分离数据读取与纯函数计算，对跨年周、零分钟和未知分钟写表驱动测试。练习为模型建立可复算的事实基准。
5. **反馈上下文**（`src/lifeagent/ai.py` 的 feedback 与 `schemas.py` 的 Advice）。为允许发送给模型的字段建立独立契约。比较不同信息量下的建议质量，测试原文不会进入反馈上下文、模型不能选择未记录的类别。

## 1. React 与确认边界

**问题与调用链**　怎样让用户发现模型错误？从 [web/main.tsx](../web/main.tsx) 的 App、open 和 web/api.ts 的 api 开始。表单提交 → POST /api/entries → main.record → ai.extract → entries → open → change 修改副本 → PUT /api/entries/{id} → main.confirm → reload → useEffect 查询统计和历史。

**取舍**　编辑副本使原文和确认结果分离。一次日记作为整体更新，多个页面同时修改需要处理 409。App 集中了许多状态，拆分时要保留刷新和错误处理。

**练习与验证**　抽出受控的活动编辑器。阅读 [React 状态管理](https://react.dev/learn/managing-state) 和 [FastAPI 请求体](https://fastapi.tiangolo.com/tutorial/body/)。运行 `uv run pytest -k journal`，再开两个页面编辑同一条记录，第二次保存应提示冲突。检查窄屏、空分钟和添加第二项。

## 2. Ollama 客户端

**问题与调用链**　如何在不改业务代码时更换模型？[probe.main](../src/lifeagent/probe.py) 或 main.record → ai.extract → ai.generate → [llm.Ollama.chat](../src/lifeagent/llm.py) → /api/show → /api/chat → 原始 HTTP 正文。config.Settings 决定模型和服务地址。MockClient 实现相同 chat(messages, schema) 接口。

**取舍**　非流式 HTTP 易于观察协议，禁用代理和重定向，模型先做远程别名检查。每次多一次请求，长推理时界面需要等待。120 秒是 HTTPX 的网络超时，非整个任务的绝对时限。

**练习与验证**　参考 [Ollama Show](https://docs.ollama.com/api/show)、[Chat](https://docs.ollama.com/api/chat) 和 [HTTPX 超时](https://www.python-httpx.org/advanced/timeouts/)，分离连接与读取超时。运行 `uv run pytest -k "protocol or timeout or remote_alias or local_only"`。单独运行 `uv run python -m lifeagent.probe`，它只使用虚构数据，不启动 Web 或数据库。确认输出里的模型名，mock 成功不能证明真实模型可用。

## 3. 结构化输出与 Prompt

**问题与调用链**　如何让一段话产生多项活动并保留未知值？[ai.extract](../src/lifeagent/ai.py) → messages → generate → [Extraction.model_json_schema](../src/lifeagent/schemas.py) → chat 的 format → json.loads 解析外层信封 → model_validate_json 解析正文 → Activity → main.record 保存候选。确认时 Revision 再校验一次。

**取舍**　minutes 是必填但可为 null 的严格整数，禁止额外字段。协议可发现负时长和错类型，无法证明模型没有编造时长。日期交由用户指定，描述保留其他领域细节。

**练习与验证**　读 [Structured Outputs](https://docs.ollama.com/capabilities/structured-outputs) 和 [Pydantic JSON Schema](https://docs.pydantic.dev/latest/concepts/json_schema/)。尝试为候选增加原文证据片段并在服务端检查子串。运行 `uv run pytest -k "invalid_output or protocol or journal"`，另加伪造证据、多活动和未知时长样例。修改持久化格式时兼容旧记录。

## 4. 持久化与确定性统计

**问题与调用链**　怎样防止未确认活动或重试导致重复统计？[main.record](../src/lifeagent/main.py) → [db.entries](../src/lifeagent/db.py) → confirm 的版本条件更新 → main.stats → [stats.summarize](../src/lifeagent/stats.py) → GET /api/stats → App。周目标通过 set_goal 写入 goals，在同一次统计中计算进度。

**取舍**　短事务避开模型等待，JSON 数组简化整篇保存。按时段加载后在 Python 聚合，规模扩大时需要测量内存开销。已知时长合计为零可能意味着全部未知，应同时查看 unknown。

**练习与验证**　参考 [SQLAlchemy 事务](https://docs.sqlalchemy.org/en/20/core/connections.html) 和 [Alembic 迁移](https://alembic.sqlalchemy.org/en/latest/autogenerate.html)。先把分组计算提取为纯函数，再加跨年周、零分钟和全未知样例。运行 `uv run pytest -k journal`，观察 tests/conftest.py 中 engine 如何创建独立 PostgreSQL schema 并使用 Alembic 迁移。比较修改前后的统计 JSON。

## 5. Context Engineering 与反馈

**问题与调用链**　如何给出建议，又不让模型生成统计数字？App 反馈按钮 → main.feedback → stats.summarize → ai.feedback → messages → generate → Ollama.chat → schemas.Advice.check_focus → reports → React 用 facts 拼装事实、推测和建议。

**取舍**　模型看到选定区间的分组统计、周目标及可用的匿名书单事实，无法读取日记、工作内容或疾病史。枚举限制输出，防止凭空给出数值和诊断，但可选建议有限。没有确认活动且无有效书籍时返回 400。模型失败不影响已有统计。

**练习与验证**　参考 [Pydantic 校验上下文](https://docs.pydantic.dev/latest/concepts/validators/#validation-context)。尝试加入连续几天有记录的天数，由 Python 计算，禁止传入日记原文。运行 `uv run pytest -k "context or journal or timeout"`，断言请求只含允许字段，拒绝不存在的类别。比较相同事实换模型后数字是否一致。

## 6. 调试与评估

**问题与调用链**　如何区分网络失败、输出不合法和语义错误？ai.generate 计时并构建 trace → main.record 写 entries.trace，或 main.feedback 写 reports.trace → 测试用 SQLAlchemy 查询。看 schema、model、elapsed_ms、error、issues，确有需要才在虚构测试库内检查 raw。传输未返回成功正文时 raw 可能为空。

**取舍**　原始响应便于回放却会扩大隐私风险。当前本机数据库明文保存，没有自动清理。成功校验不代表语义正确。不要把原始行放到日志、截图或提交中。

**练习与验证**　读 [HTTPX MockTransport](https://www.python-httpx.org/advanced/transports/#mock-transports) 和 [pytest 参数化](https://docs.pytest.org/en/stable/how-to/parametrize.html)。从 [tests/test_flow.py](../tests/test_flow.py) 的 transport、test_context 开始，加入模型不存在、空响应、额外字段样例。固定虚构数据集，分别统计 schema 通过率、类别和时长准确率、耗时。运行 `uv run pytest -q`，另用真实本地模型重复探针，分别记录结果。

## 书单练习路线

1. 对照上表第 9 步，跟踪 web/main.tsx 的阅读选项 → schemas.ConfirmedActivity → main.confirm → books.update_progress。用两个标签页制造 409，观察为什么旧版本不会写入书单。比较未选书、显式空分钟和省略分钟。
2. 从 web/Books.tsx 的手动进度表单跟到 books.book_router 内的 progress → update_progress → find、completion、save_change。对照 db.py 和迁移，观察 [PostgreSQL 行锁](https://www.postgresql.org/docs/17/explicit-locking.html#LOCKING-ROWS) 和 [ON CONFLICT](https://www.postgresql.org/docs/17/sql-insert.html) 如何保护快照和历史。练习将完成规则写成状态表，用页数前进、回退和手动覆盖验证。
3. 从 main.feedback 跟到 stats.reading_facts → ai.reading_review → schemas.ReadingAdvice.check_evidence，再看 ai.schedule → Advice.check_focus。阅读 [Pydantic 校验上下文](https://docs.pydantic.dev/latest/concepts/validators/#validation-context)。练习构造与事实冲突的模型输出，确认页面仍显示统计和另一项有效建议。运行 `uv run pytest tests/test_books.py`，再跑全套回归。


## 长期阅读书单与手记提示

只填书名新增一本虚构书，记录 20 分钟，补填总页数再清空。对照 books.py 中 present、update_progress 和 stats.py 中 reading_facts，验证未知百分比保持 null。
