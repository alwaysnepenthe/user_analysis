# Backend Service

这个目录把原来的 notebook 式分析脚本改造成了一个可服务化的 Python 后端，目标是从 `UserBehavior.csv` 中分块读取行为数据，完成统计分析，并将结果写入 MySQL。

## 功能范围

- 复用原脚本的核心分析逻辑：数据清洗、按天统计、按小时统计、商品维度行为聚合、RFM 用户分层。
- 新增后端所需能力：按分钟生成“实时在线用户数”快照，并通过 API 提供查询。
- 将处理结果落到 MySQL，保留每次分析运行记录，方便前端或其他服务读取。

## 目录说明

- `config.py`: 环境配置。
- `database.py`: SQLAlchemy 引擎、会话和建表入口。
- `models.py`: MySQL 表结构。
- `analytics.py`: CSV 分块聚合逻辑。
- `service.py`: 管线执行和查询服务。
- `main.py`: FastAPI 应用入口。
- `cli.py`: 命令行触发分析任务。

## 数据库表

- `analysis_runs`: 每次分析任务的总览结果。
- `daily_metrics`: 每日行为统计。
- `hourly_metrics`: 每小时行为统计。
- `item_metrics`: 商品维度聚合结果，包含总浏览、收藏、加购、购买次数。
- `online_user_snapshots`: 按分钟生成的在线用户快照。
- `user_segment_metrics`: RFM 用户分层汇总结果。

## 在线用户定义

这里采用“滑动窗口活跃用户”定义实时在线用户数：

- 以分钟为粒度对行为日志做切片。
- 在每个时间点统计最近 `ONLINE_WINDOW_MINUTES` 分钟内发生过任意行为的去重用户数。
- 默认窗口为 5 分钟，可通过环境变量调整。

这种定义更适合离线行为日志回放，也方便前端展示在线趋势曲线。

## 运行方式

先准备 MySQL 数据库，例如：

```sql
CREATE DATABASE user_analysis CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

再设置环境变量：

```powershell
$env:DATABASE_URL = "mysql+pymysql://root:password@127.0.0.1:3306/user_analysis?charset=utf8mb4"
$env:CSV_PATH = "UserBehavior.csv"
$env:ANALYSIS_START = "2017-11-25"
$env:ANALYSIS_END = "2017-12-03"
$env:ONLINE_WINDOW_MINUTES = "5"
```

执行一次数据同步：

```powershell
uv run user-analysis-sync
```

启动 API 服务：

```powershell
uv run user-analysis-api
```

## API 示例

- `POST /api/v1/pipeline/run`: 重新执行分析并写入 MySQL。
- `GET /api/v1/overview`: 获取最新总览。
- `GET /api/v1/trends/daily`: 获取每日趋势。
- `GET /api/v1/trends/hourly`: 获取每小时趋势。
- `GET /api/v1/items/top?behavior_type=pv&limit=10`: 获取商品排行。
- `GET /api/v1/online-users/latest`: 获取最近一分钟在线用户数。
- `GET /api/v1/online-users/timeline?limit=120`: 获取在线用户趋势。
- `GET /api/v1/segments`: 获取 RFM 客户分层。
