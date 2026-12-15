# LifeAgent · 生活手记

本地单用户应用。输入一天的自然语言日记，逐项核对模型提取的活动、描述和分钟，再确认保存。日期由你指定，跨日记录请拆开输入。工作进度、心率、读书笔记等保留在描述和原文里，目前统计活动次数和已知时长。

## Windows 11 快速启动

在仓库根目录使用 PowerShell。需要 Python 3.12、uv、Node.js 22.12+（推荐 24）和已安装的 Ollama。React 构建后由 FastAPI 同源提供，无须单独的前端服务。

1. 在 Windows 用户环境变量中设置 `OLLAMA_NO_CLOUD=1`，完全退出并重新打开 Ollama，让服务读取配置。保持默认回环监听，运行 `ollama list`，选择已安装的本地模型。若未运行桌面程序，可在单独的 PowerShell 中设置 `$env:OLLAMA_NO_CLOUD="1"` 后运行 `ollama serve`。不要重复启动服务。
2. 首次运行以下命令。在记事本里把 `LIFEAGENT_OLLAMA_MODEL` 改为列表中的完整名称，确认时区，保存并关闭。示例默认值为 `qwen3:4b`。程序不会拉取模型。

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
uv sync --locked
npm --prefix web ci
npm --prefix web run build
uv run alembic upgrade head
uv run python -m lifeagent.probe
uv run uvicorn lifeagent.main:app --host 127.0.0.1 --port 8008 --no-access-log
```

3. 浏览器打开 http://127.0.0.1:8008/ ，接口文档在 /docs。以后在仓库根目录运行最后一行即可。修改 React 后重新构建并重启。若端口被占用，可改成其他空闲本机端口。手机布局支持窄屏，默认手机不能通过局域网访问电脑。

用虚构样例“读书 20 分钟，练琴半小时，散步了一会儿”验收。检查三项的分钟分别为 20、30 和空白。将阅读改为 25 后确认，日视图应显示 55 已知分钟和 1 项未知。切到周视图，设阅读目标 50 分钟，空库应显示 50%。生成反馈，核对事实。通过日期或全部历史修改、删除记录。

## 数据与故障恢复

默认使用当前目录 lifeagent.db，适合单机快速使用。使用 PostgreSQL 17 时，在 .env 中启用两行数据库配置，填入相同本地密码，URL 中的特殊字符需编码。先运行 `docker compose up -d --wait db`，然后运行 `uv run alembic upgrade head` 并重启应用。首次启动 Compose 会拉取镜像。数据库仅映射 127.0.0.1。切换连接不会复制旧数据。迁移前备份，保留 Docker 卷。

模型离线、超时或输出无效时，原文仍保存在历史中，可手动补齐。反馈不可用时仍能查询统计。http_404 通常需要核对模型名与 Ollama 版本。若页面无内容，先确认构建、迁移和当前目录。应用没有登录或静态加密，仅在可信本机运行。原文、模型响应、汇总快照同样敏感。删除记录会删除对应提取信息，之前生成的反馈快照仍保留。请勿公开数据库或日志。

## 开发验证

`uv run pytest -q` 使用临时 SQLite 与模拟模型。PostgreSQL 测试需先单独创建空库 lifeagent_test，设置 LIFEAGENT_DATABASE_URL 到该测试库并执行迁移，然后将 LIFE_TEST_URL 设置为同一 URL（如 postgresql+psycopg://.../lifeagent_test?connect_timeout=5）。仅对专用测试库执行。Mock 演示可在单独终端设置 `$env:LIFEAGENT_MOCK="true"` 和 `$env:LIFEAGENT_DATABASE_URL="sqlite:///demo.db"`，再迁移、启动。模拟提取固定为虚构阅读 20 分钟，关闭该终端可恢复配置。真实模型需在家庭电脑另行验收。

[架构](docs/ARCHITECTURE.md) · [学习指南](docs/LEARNING_GUIDE.md) · [路线](docs/ROADMAP.md) · [决策](docs/DECISIONS.md) · [学习记录](docs/LEARNING_LOG.md)
