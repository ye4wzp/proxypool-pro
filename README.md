# 🚀 ProxyPool Pro

> 现代化代理池系统 — [jhao104/proxy_pool](https://github.com/jhao104/proxy_pool) 的重写优化版

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## ✨ 特性

- 🗄️ **零外部依赖存储** — SQLite替代Redis，开箱即用
- ⚡ **异步并发验证** — aiohttp 50并发验证代理，速度提升10x
- 📊 **质量评分系统** — 代理按响应时间、匿名度、成功率自动打分
- 🌐 **现代REST API** — FastAPI + 自动Swagger文档
- 🔄 **自动调度** — 定时抓取新代理 + 验证淘汰失效代理
- 📡 **多源抓取** — 5+免费代理源，可扩展
- 🔧 **CLI工具** — 支持独立抓取/验证/查看状态

## 🚀 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 启动完整服务（API + 自动抓取 + 自动验证）
python run.py

# 访问 API 文档
open http://localhost:5010/docs
```

## 📡 API 使用

```bash
# 获取一个高质量代理
curl http://localhost:5010/get

# 按协议筛选
curl http://localhost:5010/get?protocol=https

# 获取所有代理
curl http://localhost:5010/get_all

# 查看代理池统计
curl http://localhost:5010/count

# 删除代理
curl http://localhost:5010/delete?proxy=1.2.3.4:8080

# 健康检查
curl http://localhost:5010/health
```

### 响应示例

```json
{
  "proxy": "1.2.3.4:8080",
  "protocol": "https",
  "score": 90,
  "speed": 0.45,
  "anonymity": "anonymous",
  "success_rate": "85.7%"
}
```

## 🔧 CLI 命令

```bash
# 仅抓取代理
python run.py --fetch-only

# 仅验证现有代理
python run.py --validate-only

# 查看代理池状态
python run.py --count

# 自定义端口
python run.py --port 8080
```

## 📋 与原项目对比

| 特性 | proxy_pool (原版) | ProxyPool Pro |
|------|-------------------|---------------|
| 存储 | Redis (需安装) | SQLite (零依赖) |
| 验证 | 同步单线程 | 异步50并发 |
| 评分 | 无 | 质量评分0-100 |
| API | Flask | FastAPI + 自动文档 |
| 协议 | HTTP/HTTPS | HTTP/HTTPS/SOCKS |
| Python | 2.x/3.x | 3.10+ |

## ⚙️ 配置

通过环境变量配置：

| 变量 | 默认值 | 说明 |
|------|--------|------|
| PROXY_POOL_PORT | 5010 | API端口 |
| FETCH_INTERVAL | 300 | 抓取间隔(秒) |
| VALIDATE_INTERVAL | 600 | 验证间隔(秒) |
| MAX_CONCURRENT | 50 | 最大并发验证数 |
| VALIDATE_TIMEOUT | 10 | 验证超时(秒) |

## 📄 License

MIT License
