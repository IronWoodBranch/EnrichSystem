# V0.1 数据流

单用户、单进程。FastAPI 同源托管 web/dist，SQLAlchemy Core 通过 psycopg 访问 PostgreSQL 17。Compose 和应用共用 .env 中的本机密码，Alembic 与运行时共用连接工厂，Ollama 独立运行。配置从环境变量和根目录 .env 加载，修改后重启。前端只访问相对路径 /api。模型不能访问数据库。

1. web/main.tsx 的 App 通过 GET /api/config 获取时区对应的今天、类别和模型名。用户选择归属日，输入原文。POST /api/entries 接收 Input，先提交 entries 行，版本 0，未确认。
2. main.record 在事务外调用 ai.extract。llm.Ollama.chat 只向回环服务发送模型名查询 /api/show，检查远程来源后再 POST /api/chat。messages 把原文放在 user 消息中，format 由 Extraction 的 JSON Schema 生成。
3. ai.generate 解析信封和 message.content，用 Pydantic 校验。第二次事务保存 items、trace 并增加版本。错误时 items 为空，原文可从历史重新打开。进程中断留下的版本 0 也可人工确认。
4. React 编辑副本，PUT /api/entries/{id} 提交 Revision。main.confirm 以 id 和 version 条件更新整条日记，冲突返回 409。已确认行可再次修改，原文不变。每条日记只有一个归属日。历史按 day、created 倒序，每页 50，日期筛选含首尾。删除需当前版本。
5. GET /api/stats 只读取确认行。stats.summarize 按日或周一至周日累加。unknown 单列计数，已知分钟不含未知。活动重叠不会去重。目标为当前每类每周分钟数，完成率向下取整，可超过 100%，历史周同样使用当前目标。
6. POST /api/feedback 重新读取事实，向本机模型传日记汇总，有书时还提供独立的阅读事实。Advice 允许选择日记已有类别及枚举建议，有书时也可选择阅读。服务返回 facts、advice、error。前端从同一份 facts 渲染数字，切换日期或修订后重新请求。模型失败仍可查看统计。

## 存储与保留

- entries 使用 UUID 字符串主键和 day 索引。created 为 UTC ISO 时间，text 为不可改原文，items 为当前活动 JSON 数组，confirmed 和 version 控制状态。trace 含原始模型信封、模型、schema、耗时、错误码与校验问题。error 为 null 表示通过。普通列表不返回 trace。
- goals 用类别作主键，PUT 新增或替换，DELETE 移除。
- reports 按 UUID 保存生成时的汇总与反馈 trace，独立于当前统计。当前没有自动清理、全文检索或历史版本回放。手工修正不覆盖模型原始响应。日志关闭请求访问记录，数据库异常隐藏绑定参数。
- migrations/versions 固定初始结构，修改 metadata 后用 alembic revision --autogenerate 生成并审阅差异。不要用 create_all 替代生产迁移。

## 阅读书单

- Alembic 从 a20664eca3a7 升至 78e1c7b79ab7，再升至 b743af911501，允许总页数为空。books 保存当前状态，reading_sessions 用 (book_id, day) 唯一定位每日快照，reading_history 追加前后 JSON、来源和操作时间。删除只改 deleted_at，默认查询和反馈过滤已删除书。降级到 78e1c7b79ab7 前必须补齐总页数，再降到 a20664eca3a7 会删除三张书单表。
- web/Books.tsx 和 web/main.tsx 共用 web/api.ts。手动 PUT /api/books/{id}/progress 与日记确认复用 books.update_progress。SELECT FOR UPDATE 串行化同书写入，一个事务内更新书、覆盖每日快照和追加历史。已知总页数时百分比取当前页乘 100 整除总页数，否则返回 null。进度不填页码时沿用锁定行的当前页。列表以每日快照聚合最近阅读日期、已知分钟和天数。自动完成随页数回退而解除，手动完成需显式取消。
- PUT /api/entries/{id} 的阅读项可带 book_id、book_page 和 book_minutes。省略分钟沿用活动分钟，显式 null 表示未知。main.confirm 先按版本提交日记，再逐项独立提交进度，使用日记日期，服务端指定 entry_confirm。冲突返回 409，进度失败通过成功响应的 book_errors 逐项说明。普通进度请求来源固定为 manual。
- GET /api/stats 和周目标仍只读确认日记。POST /api/feedback 在同一个可重复读快照内组装 diary_stats 和 reading_books，兼容字段 facts 仍指日记统计。书籍状态取当前值，最近记录截至区间末，已知分钟和未知条数按区间汇总。反馈不传原文、书名、备注或书籍 ID。有书时先生成 reading_advice，再独立生成 advice，分别返回 reading_error 和 error。无书时沿用日记反馈。两类事实均为空时返回 400。
