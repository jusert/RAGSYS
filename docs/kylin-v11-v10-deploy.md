# 银河麒麟高级服务器操作系统 V11/V10 复现部署方案

本文档用于在银河麒麟高级服务器操作系统 V11/V10 上复现部署 RAGSYS：本地 llama.cpp 模型服务 + FastAPI 后端 + Vue 前端 + SQLite/ChromaDB 知识库。

## 1. 基础环境

建议资源：

- CPU：8 核及以上
- 内存：16 GB 及以上，建议 32 GB
- 磁盘：30 GB 以上可用空间
- 架构：x86_64 或 LoongArch64，LoongArch 建议源码编译 llama.cpp

安装系统包：

```bash
sudo dnf install -y git gcc gcc-c++ make cmake python3 python3-devel python3-pip sqlite sqlite-devel curl tar
```

如系统使用 `yum`：

```bash
sudo yum install -y git gcc gcc-c++ make cmake python3 python3-devel python3-pip sqlite sqlite-devel curl tar
```

Node.js 建议使用系统源或离线包安装 Node 20/22 LTS：

```bash
node --version
npm --version
```

## 2. 放置项目和模型

目录建议：

```bash
sudo mkdir -p /opt/ragsys
sudo chown -R "$USER:$USER" /opt/ragsys
cd /opt/ragsys
```

复制项目到 `/opt/ragsys`，确认以下文件存在：

```text
models/Qwen_Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf
models/mmproj-model-f16.gguf
models/bge-small-q8-zh-v1.5.gguf
摩托车发动机维修手册.pdf
llama.cpp/
backend/
frontend/
```

复制手册到后端默认目录：

```bash
mkdir -p backend/data/manuals
cp 摩托车发动机维修手册.pdf backend/data/manuals/
```

## 3. 一键初始化

```bash
cd /opt/ragsys
./init_venv.sh
```

该脚本会自动执行：

```text
1. 创建/更新 backend/.venv
2. 安装后端 Python 依赖
3. 编译 llama.cpp
4. 尝试安装前端 Vue/Vite 依赖
5. 初始化 SQLite 并导入维修手册
```

常用选项：

```bash
PYTHON=python3.10 ./init_venv.sh
RAGSYS_INSTALL_SYSTEM_DEPS=1 ./init_venv.sh
RAGSYS_SKIP_LLAMA_BUILD=1 ./init_venv.sh
RAGSYS_SKIP_FRONTEND=1 ./init_venv.sh
RAGSYS_FRONTEND_REQUIRED=1 ./init_venv.sh
RAGSYS_INSTALL_SYSTEMD=1 ./init_venv.sh
```

如果需要手动编译 `llama.cpp`，仍可执行：

```bash
cd /opt/ragsys/llama.cpp
cmake -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j"$(nproc)"
./build/bin/llama-server --version
```

## 4. 启动服务

推荐方式：直接启动后端。`run_backend.sh` 会自动检查并拉起 `llama.cpp` 的 LLM 服务和 embedding 服务；如果 8081/8082 已经有服务在运行，则不会重复启动。

```bash
cd /opt/ragsys
./backend/run_backend.sh
```

模型日志：

```text
/opt/ragsys/backend/logs/llm.log
/opt/ragsys/backend/logs/embed.log
```

如果只想启动 FastAPI，不自动启动模型服务：

```bash
RAGSYS_AUTO_START_MODELS=0 ./backend/run_backend.sh
```

单独调试时也可以分别启动模型服务：

```bash
./backend/run_llm.sh
./backend/run_embed.sh
```

如果 `--pooling cls` 启动异常，把 `backend/run_embed.sh` 中的 `--pooling cls` 改为：

```bash
--pooling mean
```

## 5. 导入维修手册

`init_venv.sh` 已经会自动导入维修手册。需要手动重建索引时再执行：

```bash
cd /opt/ragsys
backend/.venv/bin/python backend/app/scripts/ingest_manual.py backend/data/manuals/摩托车发动机维修手册.pdf
```

如果 embedding 服务暂未启动，脚本仍会把 PDF 文本写入 SQLite，系统可先使用关键词检索；之后重启 embedding 服务再重新执行入库脚本即可写入 Chroma。

## 6. 验证后端

```bash
curl http://127.0.0.1:8000/api/health
curl 'http://127.0.0.1:8000/api/workflows?equipment_type=摩托车发动机&maintenance_level=常规检修'
```

如果第 4 步已启动 `run_backend.sh`，这里不需要再次启动后端。

手动启动后端的命令仍是：

```bash
cd /opt/ragsys
./backend/run_backend.sh
```

## 7. 启动前端

```bash
cd /opt/ragsys/frontend
npm install --registry=https://registry.npmmirror.com --no-audit --no-fund
npm run dev
```

浏览器访问：

```text
http://服务器IP:5173
```

如果部署现场 npm registry 不稳定，可先使用免构建演示页：

```bash
cd /opt/ragsys/frontend
python3 -m http.server 5173
```

访问：

```text
http://服务器IP:5173/standalone.html?api=http://服务器IP:8000
```

生产构建：

```bash
npm run build
npm run preview
```

## 8. systemd 服务

创建 `/etc/systemd/system/ragsys-llm.service`：

```ini
[Unit]
Description=RAGSYS llama.cpp Qwen VL Service
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/ragsys
ExecStart=/opt/ragsys/backend/run_llm.sh
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

创建 `/etc/systemd/system/ragsys-embed.service`：

```ini
[Unit]
Description=RAGSYS llama.cpp Embedding Service
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/ragsys
ExecStart=/opt/ragsys/backend/run_embed.sh
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

创建 `/etc/systemd/system/ragsys-backend.service`：

```ini
[Unit]
Description=RAGSYS FastAPI Backend
After=network.target ragsys-llm.service ragsys-embed.service

[Service]
Type=simple
WorkingDirectory=/opt/ragsys
ExecStart=/opt/ragsys/backend/run_backend.sh
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

启用：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now ragsys-llm ragsys-embed ragsys-backend
sudo systemctl status ragsys-backend
```

## 9. 常见问题

端口占用：

```bash
ss -ltnp | grep -E ':8000|:8081|:8082|:5173'
```

修改端口：

- 后端端口：`PORT=8001 ./backend/run_backend.sh`
- LLM 端口：修改 `backend/run_llm.sh` 的 `--port`
- Embedding 端口：修改 `backend/run_embed.sh` 的 `--port`，并同步设置 `RAGSYS_EMBED_BASE_URL`

离线部署：

```bash
backend/.venv/bin/pip download -r backend/requirements.txt -d wheels
backend/.venv/bin/pip install --no-index --find-links=wheels -r backend/requirements.txt
npm install --offline
```

生产防火墙：

```bash
sudo firewall-cmd --add-port=8000/tcp --permanent
sudo firewall-cmd --add-port=5173/tcp --permanent
sudo firewall-cmd --reload
```
