# V0.1 数据流

单用户、单进程。FastAPI 同源托管 web/dist，SQLAlchemy Core 通过 psycopg 访问 PostgreSQL 17。Compose 和应用共用 .env 中的本机密码，Alembic 与运行时共用连接工厂，Ollama 独立运行。配置从环境变量和根目录 .env 加载，修改后重启。前端只访问相对路径 /api。模型不能访问数据库。

1. web/main.tsx 的 App 通过 GET /api/config 获取时区对应的今天、类别和模型名。用户选择归属日，输入原文。POST /api/entries 接收 Input，先提交 entries 行，版本 0，未确认。
2. main.record 在事务外调用 ai.extract。llm.Ollama.chat 只向回环服务发送模型名查询 /api/show，检查远程来源后再 POST /api/chat。messages 把原文放在 user 消息中，format 由 Extraction 的 JSON Schema 生成。
3. ai.generate 解析信封和 message.content，用 Pydantic 校验。第二次事务保存 items、trace 并增加版本。错误时 items 为空，原文可从历史重新打开。进程中断留下的版本 0 也可人工确认。
4. React 编辑副本，PUT /api/entries/{id} 提交 Revision。main.confirm 以 id 和 version 条件更新整条日记，冲突返回 409。已确认行可再次修改，原文不变。每条日记只有一个归属日。历史按 day、created 倒序，每页 50，日期筛选含首尾。删除需当前版本。
5. GET /api/stats 只读取确认行。stats.summarize 按日或周一至周日累加。unknown 单列计数，已知分钟不含未知。活动重叠不会去重。目标为当前每类每周分钟数，完成率向下取整，可超过 100%，历史周同样使用当前目标。
6. POST /api/feedback 重新读取事实，仅向模型传日期范围、分组计数、分钟和周目标。Advice 只允许选择已出现的类别及枚举建议。服务返回 facts、advice、error。前端从同一份 facts 渲染数字，切换日期或修订后重新请求。模型失败仍可查看统计。

## 存储与保留

- entries 使用 UUID 字符串主键和 day 索引。created 为 UTC ISO 时间，text 为不可改原文，items 为当前活动 JSON 数组，confirmed 和 version 控制状态。trace 含原始模型信封、模型、schema、耗时、错误码与校验问题。error 为 null 表示通过。普通列表不返回 trace。
- goals 用类别作主键，PUT 新增或替换，DELETE 移除。
- reports 按 UUID 保存生成时的汇总与反馈 trace，独立于当前统计。当前没有自动清理、全文检索或历史版本回放。手工修正不覆盖模型原始响应。日志关闭请求访问记录，数据库异常隐藏绑定参数。
- migrations/versions 固定初始结构，修改 metadata 后用 alembic revision --autogenerate 生成并审阅差异。不要用 create_all 替代生产迁移。
