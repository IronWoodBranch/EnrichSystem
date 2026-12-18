# V0.1 数据流

单用户、单进程。FastAPI 同源托管 web/dist，SQLAlchemy Core 通过 psycopg 访问 PostgreSQL 17。Compose 和应用共用 .env 中的本机密码，Alembic 与运行时共用连接工厂，Ollama 独立运行。配置从环境变量和根目录 .env 加载，修改后重启。前端只访问相对路径 /api。模型不能访问数据库。

1. web/main.tsx 的 App 通过 GET /api/config 获取时区对应的今天、类别和模型名。用户选择归属日，输入原文。POST /api/entries 接收 Input，先提交 entries 行，版本 0，未确认。
2. main.record 在事务外调用 ai.extract。llm.Ollama.chat 只向回环服务发送模型名查询 /api/show，检查远程来源后再 POST /api/chat。messages 把原文放在 user 消息中，format 由 Extraction 的 JSON Schema 生成。
3. ai.generate 解析信封和 message.content，用 Pydantic 校验。第二次事务保存 items、trace 并增加版本。错误时 items 为空，原文可从历史重新打开。进程中断留下的版本 0 也可人工确认。
4. React 编辑副本，PUT /api/entries/{id} 提交 Revision。main.confirm 以 id 和 version 条件更新整条日记，冲突返回 409。已确认行可再次修改，原文不变。每条日记只有一个归属日。历史按 day、created 倒序，每页 50，日期筛选含首尾。删除需当前版本。
5. GET /api/stats 在可重复读事务中读取已确认日记的非运动项和有效训练。stats.summarize 按日或周一至周日累加。unknown 单列计数，已知分钟不含未知。活动重叠不会去重。目标为当前每类每周分钟数，完成率向下取整，可超过 100%，历史周同样使用当前目标。
6. POST /api/feedback 重新读取事实，仅向模型传日记汇总、训练汇总与周目标。Advice 只允许选择已出现的类别及枚举建议。服务返回 facts、advice、error。前端从同一份 facts 渲染数字，切换日期或修订后重新请求。模型失败仍可查看统计。

## 存储与保留

- entries 使用 UUID 字符串主键和 day 索引。created 为 UTC ISO 时间，text 为不可改原文，items 为当前活动 JSON 数组，confirmed 和 version 控制状态。trace 含原始模型信封、模型、schema、耗时、错误码与校验问题。error 为 null 表示通过。普通列表不返回 trace。
- goals 用类别作主键，PUT 新增或替换，DELETE 移除。
- reports 按 UUID 保存生成时的汇总与反馈 trace，独立于当前统计。当前没有自动清理、全文检索或历史版本回放。手工修正不覆盖模型原始响应。日志关闭请求访问记录，数据库异常隐藏绑定参数。
- migrations/versions 固定初始结构，修改 metadata 后用 alembic revision --autogenerate 生成并审阅差异。不要用 create_all 替代生产迁移。

## 健身训练数据流

- web/main.tsx 的确认请求成功后才给 web/Workouts.tsx 传入可补记项。选择补记预填日期与有效分钟，用户再次保存时才 POST /api/workouts。workouts.workout_router 中的 create 加锁校验来源日记存在、已确认且含运动。训练写入和日记确认分属两个事务。冲突返回 409，补记失败保留表单。
- GET /api/workouts 和 GET /api/workouts/summary 接受 day、weekly，默认配置时区当天、单日。训练面板传 weekly=true。列表按日期、创建时间倒序。GET /api/workouts/deleted 跨日期列出已删除项。GET、PUT、DELETE /api/workouts/{id} 对应查询、完整修改可编辑字段和软删除。POST /api/workouts/{id}/restore 恢复。修改前锁行检查删除状态。
- 迁移 b45c8a27e310 基于 a20664eca3a7，新增 workouts。id 为 UUID 字符串，day 与可空 entry_id 各建索引，日期、类型和分钟必填，notes 可空。created_at、updated_at、deleted_at 使用带时区时间戳。降级将删除训练表。
- stats.workout_summary 只选日期、类型和分钟，按类型聚合并按日期去重。stats.summarize 先跳过日记运动项，再将有效训练写入 totals 的运动桶，source 为 workouts，其他为 entries。按汇总分钟乘 100 整除目标计算完成率。
- POST /api/feedback 在有训练时先运行 ai.review_training，再由 ai.feedback 独立给出安排。ai.feedback_sources 拆分 diary_stats、workout_stats、goals。返回 facts 快照、workout_review、workout_error、advice 和 error。训练评价的调试信息位于 reports.trace.workout。模型错误不影响事实和列表。
