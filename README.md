# Apple Watch Health Monitor

一个本地优先的 Apple Watch / iPhone 健康数据监测项目。它把 Health Auto Export、iOS 快捷指令、iCloud / OneDrive JSON 文件或 MQTT 推送的数据汇总到 SQLite，计算 7/30 天趋势、z-score 异常和跨指标相关性，并可选使用本地 LLM 生成中文日报。

> 这是个人健康数据分析工具，不是医疗器械，不提供诊断或治疗建议。项目默认把数据保存在本机；只有你主动配置外部模型或推送服务时，数据才可能离开设备。

## 功能

- 接收 Health Auto Export JSON、自定义扁平 JSON、JSON 文件夹和 MQTT 消息
- SQLite 本地持久化，支持重复导入后按日期和指标更新
- 7/30 天均值、周同比、趋势斜率与跨指标关联系数
- 基于滚动基线的 z-score 异常检测
- 响应式网页看板
- 本地 OpenAI-compatible 接口生成中文日报
- LLM 离线时自动回退到纯规则日报
- 仅使用 Python 标准库即可运行核心服务

## 架构

```mermaid
flowchart LR
    A[iPhone / Apple Watch] --> B[Health Auto Export]
    A --> C[iOS Shortcuts]
    B --> D[MQTT or JSON export]
    C --> D
    D --> E[health-monitor]
    D --> F[iCloud / OneDrive folder]
    F --> E
    E --> G[(SQLite)]
    E --> H[Trends / anomalies / correlations]
    H --> I[Web dashboard]
    H --> J[Optional local LLM report]
```

核心文件：

| 文件 | 用途 |
| --- | --- |
| `server.py` | HTTP 服务、看板静态页和 JSON API |
| `core.py` | SQLite、数据归一化、趋势、异常、相关性和日报 |
| `import_folder.py` | 扫描 iCloud / OneDrive 导出目录 |
| `mqtt_receiver.py` | 可选 MQTT 接收器 |
| `daily_report.py` | 命令行日报生成与可选 Bark 推送 |
| `dashboard.html` | 单页看板 |

## 快速开始

要求 Python 3.11+。

```bash
python server.py
```

浏览器打开：

```text
http://127.0.0.1:8123/
```

安装 MQTT 可选依赖：

```bash
pip install -r requirements.txt
```

用样例数据验证导入链路：

```bash
python -c "import json, core; core.init_db(); print(core.ingest(json.load(open('sample_payload.json', encoding='utf-8'))))"
```

运行测试：

```bash
python -m unittest discover -s tests -v
```

Windows 也可以双击 `start-health-monitor.bat`。

## 数据接入

### 方式一：JSON 文件夹

将 Health Auto Export 的 JSON 文件同步到以下任一目录：

```text
~/iCloudDrive/HealthExport
~/iCloudDrive/Auto Export
~/iCloudDrive
~/OneDrive/HealthExport
```

也可以通过 `HEALTH_IMPORT_DIR` 指定单一目录。服务每 60 秒扫描一次，成功导入的文件会移动到目录内的 `processed/`。

### 方式二：Health Auto Export + MQTT

1. 复制 `mqtt_config.example.json` 为 `mqtt_config.json`。
2. 填写 broker、端口、TLS、topic 和凭据。
3. 安装 `paho-mqtt` 后启动 `server.py`。

`mqtt_config.json` 已被 `.gitignore` 排除，不要提交真实 broker 或账号信息。

### 方式三：HTTP REST API

服务默认只监听 `127.0.0.1`，这是有意的安全默认值。需要从手机访问时，应通过 Tailscale Serve、访问控制代理或其他带认证的内网入口转发，不建议直接把无认证端口暴露到局域网或公网。

Health Auto Export 或快捷指令可以向以下接口 POST JSON：

```text
POST /ingest
Content-Type: application/json
```

示例如下：

```json
{
  "date": "2026-01-15",
  "source": "iphone",
  "metrics": {
    "steps": 11820,
    "resting_hr": 58,
    "avg_hr": 76,
    "hrv": 52,
    "sleep_hours": 7.4,
    "weight": 61.2,
    "active_energy": 540,
    "workout_minutes": 42,
    "spo2": 98
  }
}
```

## 可选本地日报

项目默认调用 LM Studio 或其他 OpenAI-compatible 本地服务：

```text
http://127.0.0.1:1234/v1
model: qwen3-8b
```

生成一次规则或 AI 日报：

```bash
python daily_report.py
```

输出文件是 `report_latest.md`，同时追加到 `report_history.md`。这两个文件可能包含个人健康数据，默认已被 `.gitignore` 排除。

如需每天自动执行，请在系统中创建计划任务或 cron job 调用 `daily_report.py`。项目不自动安装系统计划任务。

可选 Bark 推送仅在你显式设置 `BARK_URL` 时启用；该路径会经过 Apple Push Notification service，开启前请确认自己的隐私边界。

## 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `HEALTH_PORT` | `8123` | HTTP 端口 |
| `HEALTH_DB` | `./health.db` | SQLite 路径 |
| `HEALTH_LLM_API` | `http://127.0.0.1:1234/v1` | LLM API 根地址 |
| `HEALTH_LLM_MODEL` | `qwen3-8b` | 模型 ID |
| `HEALTH_IMPORT_DIR` | 空 | 自定义 JSON 导入目录 |
| `HEALTH_MQTT_CONFIG` | `./mqtt_config.json` | MQTT 配置文件 |
| `HEALTH_REPORT_DAYS` | `7` | 日报默认窗口 |
| `HEALTH_WAIT_LLM_SEC` | `90` | 日报等待模型上线的最长秒数 |
| `BARK_URL` | 空 | 可选 Bark 推送地址 |

## API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/ingest` | 写入一天或一段健康数据 |
| `GET` | `/api/summary?days=7` | 最近窗口数据和最新值 |
| `GET` | `/api/alerts` | z-score 异常 |
| `GET` | `/api/trend?days=7` | 长期统计、趋势和相关性 |
| `GET` | `/api/history` | 历史日报 |
| `GET` | `/api/report?days=7` | 生成日报 |
| `GET` | `/health` | 服务与本地模型状态 |

## 隐私与安全

- 不要把 `health.db`、`report_latest.md`、`report_history.md`、导入目录或备份提交到 Git。
- 不要把 `mqtt_config.json`、`.env`、API key、Bearer token、cookie 或账号凭据提交到 Git。
- 服务默认绑定 `127.0.0.1`，没有应用层身份认证。
- 暴露给手机或远程设备前，应使用 Tailscale 访问控制、反向代理认证或其他可信入口。
- 健康相关性不等于因果关系，样本不足时不要据此做强烈判断。

## 当前边界

- 这是一个可运行的 MVP，不是医疗器械或临床产品。
- 异常检测基于简单 z-score；小样本下可能不稳定。
- 数据导入时间、来源和指标覆盖取决于 Health Auto Export、iOS 或你的自动化配置。
- 数据长期未更新时，`latest` 仍可能显示旧值；生产使用应增加新鲜度告警。

## 许可证

仓库当前未附带开源许可证。未选择许可证时，默认保留全部权利。发布为公开仓库前，请由项目所有者明确选择许可证。

