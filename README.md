# LifeAgent · 生活手记

本地单用户应用。输入一天的自然语言日记，逐项核对模型提取的活动、描述和分钟，再确认保存。日期由你指定，跨日记录请拆开输入。工作进度、心率、读书笔记等保留在描述和原文里，目前统计活动次数和已知时长。

## Windows 11 快速启动

从 [GitHub 下载当前开发分支 ZIP](https://github.com/IronWoodBranch/EnrichSystem/archive/refs/heads/feature/lifeagent-reading-list.zip)，完整解压到固定的私人目录。先保留旧目录和数据。

**首次自动安装**：使用普通账户双击解压目录的 `Install.cmd`。需要 Windows 11 的 WinGet。它检查并按需安装 Git、Node.js LTS、uv、Ollama 和 Docker Desktop，通过 uv 准备 Python 3.12。管理员授权、Docker 首次许可与系统重启需要本人处理。重启后重新运行同一目录的 Install.cmd。安装器只在源码匹配远端时为 ZIP 补充 Git 元数据，不会覆盖已有文件或推送。Docker 就绪后自动调用 Start.cmd，数据库与网站均仅监听本机。首次下载模型前会询问。若 Ollama 已在后台运行，请按下方步骤设置本地模式。

### 已安装工具时手动启动

1. 安装 [Node.js LTS](https://nodejs.org/)（推荐 24）和 [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/)，启动 Docker Desktop 的 Linux 容器引擎。需要 [uv](https://docs.astral.sh/uv/)，缺少时启动器会询问是否通过 WinGet 安装。uv 会准备 Python 3.12。
2. 在 Windows 用户环境变量中设置 `OLLAMA_NO_CLOUD=1`，完全退出并重新打开 Ollama。用 `ollama list` 确认本地模型。默认使用 `qwen3:4b`，如使用其他模型，首次运行后在 .env 修改 LIFEAGENT_OLLAMA_MODEL 并重启。启动器不会下载模型。
3. 双击根目录的 **Start.cmd**。首次会生成 .env、下载 PostgreSQL 17 镜像、启动数据库、迁移表、安装前端依赖并构建网页。使用虚构数据检测模型后，读取统计接口并打开 http://127.0.0.1:8008/ 。确认顶部模型名没有显示演示模式。
4. 保持终端打开。Ctrl+C 停止应用，`docker compose stop db` 停止数据库。下次双击 Start.cmd。修改前端后重新执行 `npm --prefix web run build` 并重启。

### 分步运行与调试

在项目根目录打开 CMD。Start.cmd 调用 scripts/start.py 自动完成常用步骤。手动启动时可逐项定位异常。

```bat
uv sync --locked
uv run python scripts/init_env.py
docker compose up -d --wait db
uv run alembic upgrade head
npm --prefix web ci
npm --prefix web run build
uv run python -m lifeagent.probe
uv run uvicorn lifeagent.main:app --host 127.0.0.1 --port 8008 --no-access-log
```

已安装原生 PostgreSQL 的用户可跳过 Docker。先创建专用数据库和具备建表、建 schema 权限的用户，在 .env 中设置 LIFEAGENT_DATABASE_URL 和 LIFEAGENT_POSTGRES_PASSWORD，再执行 `Start.cmd --native-db`。默认连接 127.0.0.1:5432，用户名与库名都是 lifeagent。使用同一台电脑的两个 PostgreSQL 实例时请避免占用相同端口。

用虚构样例“读书 20 分钟，练琴半小时，散步了一会儿”验收。检查三项的分钟分别为 20、30 和空白。将阅读改为 25 后确认，日视图应显示 55 已知分钟和 1 项未知。切到周视图，设阅读目标 50 分钟，空库应显示 50%。生成反馈，核对事实。通过日期或全部历史修改、删除记录。

## 数据与故障恢复

应用与集成测试只支持 PostgreSQL。旧 SQLite 文件不会自动导入或删除。如果 .env 已存在，初始化脚本不会覆盖，需按 .env.example 更新连接配置并删除旧 SQLite URL。检查终端中是否存在优先级更高的旧环境变量。

Compose 仅将数据库映射到 127.0.0.1:5432。请备份 .env 和数据库，勿提交。保留原项目目录和 Compose 卷，避免更换目录后切到另一空卷。已有卷不会随 .env 自动改密码，切勿用 down -v 排障。

模型离线、超时或输出无效时，原文仍保存在历史中，可手动补齐。反馈不可用时仍能查询统计。http_404 通常需要核对模型名与 Ollama 版本。若页面无内容，先确认构建、迁移和当前目录。应用没有登录或静态加密，仅在可信本机运行。原文、模型响应、汇总快照同样敏感。删除记录会删除对应提取信息，之前生成的反馈快照仍保留。请勿公开数据库或日志。

## 开发验证

`uv run pytest -q` 需要可连接的本地 PostgreSQL 开发库。每个集成测试创建随机独立 schema，运行真实迁移，并在结束后删除该临时 schema。测试使用模拟模型和虚构记录。只检查模型协议时可执行 `uv run pytest -k protocol`。临时演示可在独立 CMD 窗口运行 `set LIFEAGENT_MOCK=true` 再启动，使用单独的开发库，关闭该终端后恢复真实模型。

[架构](docs/ARCHITECTURE.md) · [学习指南](docs/LEARNING_GUIDE.md) · [路线](docs/ROADMAP.md) · [决策](docs/DECISIONS.md) · [学习记录](docs/LEARNING_LOG.md)

## 阅读书单

本分支为 `feature/lifeagent-reading-list`。已有开发环境升级前先备份数据库，保留原来的 .env 和 PostgreSQL 数据卷。确认连接的是预期数据库，启动数据库后运行 `uv run alembic upgrade head`。已有旧版 web/dist 时也要执行 `npm --prefix web ci` 和 `npm --prefix web run build`，再重启服务。新解压目录可能使用不同的 Compose 项目名，请先核对数据卷。

顶部「阅读书单」打开独立的 [长期书单](http://127.0.0.1:8008/#books)，切换不清空手记草稿。只填书名就能添加，总页数可后补或清空。点击书名看详情，铅笔按钮编辑或移除。按书名或备注搜索，按状态筛选，每页 10 本。累计已知时长按每日快照汇总，和日记日期无关。首页提示不会自动写进日记。编程与 LeetCode 单独统计，健身归运动。

1. 在书单添加虚构的《星港地图》120 页和《纸船日志》80 页。在「编辑书籍」可调整书名、日期、总页数、备注与完成状态。
2. 给第一本记到 120 页、20 分钟，再在同日改为 30 页并清空分钟。应由已完成变成在读 25%，详情中当天只有一条记录，时长未知，操作历史有两次。手动标记完成后回退页数仍保持完成。移除第二本，再从「已删除」恢复。
3. 在空白日使用上文日记样例，核对三项活动，为阅读选第一本，填 48 页、书单当日累计 34 分钟，日记阅读仍填 25 分钟。确认后书单显示 40%，详情来源为日记确认。日记仍为 55 已知分钟、1 项未知。生成每日和每周反馈，分别检查日记事实、书单事实、阅读评价和生活建议。演示模式固定提取一条阅读，需手动补齐其他活动。
4. 补记先选择日期，再记进度。页码留空保留当前进度，填写页码会更新当前页，包括补记旧日期。分钟填写当天累计值，同书同日以最后一次为准。自动完成日期取操作当天，可在编辑中更正。修改或删除日记不会撤销书单操作。若确认后提示书单未更新，请在书单手动修正。

书单 API 见本机 /docs。GET /api/books 与 GET /api/books/deleted 可传 day。POST /api/books 添加，GET、PUT、DELETE /api/books/{id} 分别查看、编辑和移除。该路径下 POST /restore 恢复，PUT /progress 接收 day、current_page、minutes，GET /sessions 和 GET /history 分别查看每日记录和操作历史。软删除保留数据。
