# LifeAgent 协作规则

采用自顶向下的学习方式。先交付能使用、可验证的完整流程，再沿调用链研究和重构。助手可以实现 AI 核心、业务逻辑和界面，并同步维护测试、技术决策和学习指南。无需等用户先完成底层模块。

- 在当前隔离 checkout 工作，用户明确要求时才创建 worktree。保留历史和无关文件，未经授权不提交、不推送。
- 使用 Python 3.12 和 uv，锁定依赖。运行 `uv run pytest` 与 `npm --prefix web run build`。表结构变更应提供 Alembic 迁移。入口见 README.md。
- 默认只监听回环地址，禁止向外部模型发送个人信息。测试只用虚构数据。禁止把原文、调试响应、数据库、凭据或备份提交或写入普通日志。
- 未知保持 null。LLM 只生成候选结构，用户确认后才能计入统计。统计和目标进度由程序计算。反馈区分事实、推测、建议，避免因果断言与医学诊断。
- 不自动下载模型或更改系统安全设置。明确分开报告 Mock、真实模型和数据库验证。
- 保持 README、docs/ARCHITECTURE、ROADMAP、DECISIONS、LEARNING_LOG 和 LEARNING_GUIDE 与现有实现一致。
