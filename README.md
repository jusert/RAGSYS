# RAGSYS 本地多模态检修知识系统

RAGSYS 是一个面向设备检修场景的本地可运行演示系统，核心能力是：

- 基于维修手册和案例库进行 RAG 知识检索。
- 使用本地 `llama.cpp` 推理服务生成带依据的检修建议。
- 支持文本问答、图片故障诊断、标准作业流程、案例沉淀和反馈修正。
- 数据默认保存在本机，适合离线内网环境部署验证。

当前仓库已经实现一个最小可运行版本，目标运行环境包含普通 Linux 和银河麒麟高级服务器操作系统 V11/V10。

## 技术栈

```text
前端: Vue 3 + Vite，另提供 standalone.html 免构建演示页
后端: FastAPI + Uvicorn
模型服务: llama.cpp llama-server
问答/视觉模型: Qwen_Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf
视觉投影: mmproj-model-f16.gguf
向量模型: bge-small-q8-zh-v1.5.gguf
向量库: ChromaDB
业务库: SQLite
```

## 项目结构

```text
.
├── README.md                         项目介绍、部署和运行入口
├── init_venv.sh                      一键初始化脚本
├── init_fastapi_venv.sh              兼容旧入口，实际调用 init_venv.sh
├── backend
│   ├── run_backend.sh                启动 FastAPI，并默认自动拉起模型服务
│   ├── run_llm.sh                    单独启动 Qwen2.5-VL llama.cpp 服务
│   ├── run_embed.sh                  单独启动 bge embedding 服务
│   ├── requirements.txt
│   ├── app                           后端接口、RAG、视觉诊断和数据服务
│   └── data                          SQLite、Chroma、手册和上传文件
├── frontend
│   ├── standalone.html               免构建前端
│   ├── package.json
│   └── src                           Vue 前端源码
├── deploy
│   └── kylin-v11-v10-deploy.md       银河麒麟 V11/V10 完整复现部署方案
├── docs
│   └── planning-and-recommendations.md
├── llama.cpp
└── models
```

## 核心接口

```text
GET  /api/health
POST /api/search
POST /api/chat
POST /api/chat/stream
POST /api/vision/diagnose
GET  /api/workflows
POST /api/cases
POST /api/cases/{id}/approve
POST /api/feedback
```

## 准备模型文件

确认以下文件已经放在 `models/` 目录：

```text
models/Qwen_Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf
models/mmproj-model-f16.gguf
models/bge-small-q8-zh-v1.5.gguf
```

确认维修手册存在于项目根目录或后端数据目录：

```text
摩托车发动机维修手册.pdf
backend/data/manuals/摩托车发动机维修手册.pdf
```

`init_venv.sh` 会在首次初始化时把根目录手册复制到后端数据目录。

## 一键初始化

在项目根目录执行：

```bash
./init_venv.sh
```

脚本默认完成：

- 创建或更新 `backend/.venv`。
- 安装后端 Python 依赖。
- 编译 `llama.cpp`。
- 尝试安装前端依赖。
- 初始化 SQLite。
- 导入维修手册到 SQLite 和 ChromaDB。

常用环境变量：

```bash
PYTHON=python3.10 ./init_venv.sh
PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple ./init_venv.sh
NPM_REGISTRY=https://registry.npmmirror.com ./init_venv.sh

RAGSYS_INSTALL_SYSTEM_DEPS=1 ./init_venv.sh
RAGSYS_SKIP_LLAMA_BUILD=1 ./init_venv.sh
RAGSYS_FORCE_LLAMA_BUILD=1 ./init_venv.sh
RAGSYS_SKIP_FRONTEND=1 ./init_venv.sh
RAGSYS_FRONTEND_REQUIRED=1 ./init_venv.sh
RAGSYS_SKIP_INGEST=1 ./init_venv.sh
RAGSYS_INSTALL_SYSTEMD=1 ./init_venv.sh
```

银河麒麟高级服务器操作系统 V11/V10 的完整复现步骤见 [deploy/kylin-v11-v10-deploy.md](deploy/kylin-v11-v10-deploy.md)。

## 启动后端

默认启动方式：

```bash
./backend/run_backend.sh
```

`run_backend.sh` 会先检查本机端口：

- `127.0.0.1:8081`：LLM/视觉问答服务。
- `127.0.0.1:8082`：embedding 服务。
- `0.0.0.0:8000`：FastAPI 后端。

如果 8081 或 8082 已经有服务运行，脚本不会重复启动；否则会自动调用：

```bash
./backend/run_llm.sh
./backend/run_embed.sh
```

模型服务日志：

```text
backend/logs/llm.log
backend/logs/embed.log
```

只启动 FastAPI，不自动拉起模型服务：

```bash
RAGSYS_AUTO_START_MODELS=0 ./backend/run_backend.sh
```

单独调试模型服务：

```bash
./backend/run_llm.sh
./backend/run_embed.sh
```

## 启动前端

推荐使用 Vue/Vite 前端：

```bash
cd frontend
npm install --registry=https://registry.npmmirror.com --no-audit --no-fund
npm run dev
```

访问：

```text
http://127.0.0.1:5173
```

如果没有 npm 或前端依赖暂时安装失败，可以使用免构建演示页：

```bash
cd frontend
python3 -m http.server 5173
```

访问：

```text
http://127.0.0.1:5173/standalone.html?api=http://127.0.0.1:8000
```

注意：必须在 `frontend/` 目录下启动 `python3 -m http.server`，否则浏览器会找不到 `standalone.html`。

## 验证

后端健康检查：

```bash
curl http://127.0.0.1:8000/api/health
```

检索接口：

```bash
curl -X POST http://127.0.0.1:8000/api/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"发动机 启动困难 火花塞","limit":3}'
```

完整烟测：

```bash
backend/.venv/bin/python backend/app/scripts/smoke_test.py
```

## 常见问题

### 前端页面提示 LLM 服务不可用

先确认 8081 模型服务已启动：

```bash
curl http://127.0.0.1:8081/health
```

也可以查看：

```text
backend/logs/llm.log
```

如果模型输出很慢，前端流式输出可以先看到增量内容；完整生成仍取决于机器 CPU/GPU 性能和模型量化版本。

### 页面中文乱码

通常是浏览器按错误编码解析静态页面。请使用当前仓库的 `frontend/standalone.html`，该文件已声明 UTF-8；也可以优先使用 Vite 前端启动方式。

### Chroma telemetry 报错

如果日志出现类似 `Failed to send telemetry event ... capture() takes ...`，一般不影响本地检索入库和查询。重点看接口是否返回结果、`backend/data/chroma` 是否生成、`/api/search` 是否正常。

## 更多文档

- [规划建议文档](docs/planning-and-recommendations.md)
- [银河麒麟 V11/V10 部署方案](docs/kylin-v11-v10-deploy.md)
