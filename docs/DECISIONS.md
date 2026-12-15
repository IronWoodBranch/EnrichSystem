# V0.1 技术决策与备选方案

- 自顶向下交付完整流程，后续围绕真实失败样例学习。暂不引入编排框架、向量检索或多 Agent。
- 同步 FastAPI 和 HTTPX 易于断点跟踪。HTTPX 可直接测试 Ollama 协议和超时，官方 SDK 可在接口稳定后替换。同步等待占用线程，长任务可改为后台队列。
- Pydantic 同时提供 JSON Schema 和运行时校验。模型生成的内容仍需人工核实。反馈用封闭选项限制虚构数字、诊断和因果断言，代价是措辞与个性化有限。未来可评估受约束的自由文本。
- 相比早期四表草案，每篇原文和当前活动数组共用一行，确认原子更新，避免重复。牺牲逐项 SQL 查询和完整修订历史。数据量增加后再拆活动表。统计在 Python 计算，SQL 负责范围过滤。
- PostgreSQL 17 适合长期存储。另提供 SQLite 作为默认单机启动路径，免容器即可试用。SQLAlchemy Core 共用实现，Alembic 迁移。tzdata 保障 Windows 可解析 IANA 时区。
- React 19、TypeScript、Vite 构建静态资源，lucide-react 提供图标。FastAPI 同源托管免跨域和额外运行服务。单页状态先采用 React hooks，后续可拆分组件。
- 模型连接限制在回环地址，禁用 HTTPX 环境代理，拒绝远程别名。Ollama 本身仍是信任边界，家庭使用请关闭云功能。Mock 明确标识，仅用于开发。
