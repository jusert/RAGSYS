#!/usr/bin/env bash
set -euo pipefail

# RAGSYS 一键初始化脚本
#
# 默认执行：
# 1. 创建/更新 backend/.venv
# 2. 安装后端 Python 依赖
# 3. 编译 llama.cpp
# 4. 尝试安装前端 Vue/Vite 依赖
# 5. 初始化 SQLite 并导入维修手册
#
# 常用环境变量：
#   PYTHON=python3.10                  指定 Python
#   PIP_INDEX_URL=https://...          指定 pip 镜像
#   NPM_REGISTRY=https://...           指定 npm registry
#   RAGSYS_SKIP_LLAMA_BUILD=1          跳过 llama.cpp 编译
#   RAGSYS_FORCE_LLAMA_BUILD=1         强制重新编译 llama.cpp
#   RAGSYS_SKIP_FRONTEND=1             跳过前端 npm install
#   RAGSYS_FRONTEND_REQUIRED=1         前端依赖安装失败时直接退出
#   RAGSYS_SKIP_INGEST=1               跳过手册入库
#   RAGSYS_INSTALL_SYSTEM_DEPS=1       使用 dnf/yum 安装银河麒麟系统依赖
#   RAGSYS_INSTALL_SYSTEMD=1           安装 ragsys systemd 服务
#   RAGSYS_SERVICE_USER=pxl            systemd 运行用户，默认当前用户
#   RAGSYS_SERVICE_NAME=ragsys         systemd 服务名，默认 ragsys

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"
LLAMA_DIR="$ROOT_DIR/llama.cpp"
MODELS_DIR="$ROOT_DIR/models"
MANUAL_SOURCE="$ROOT_DIR/摩托车发动机维修手册.pdf"
MANUAL_TARGET="$BACKEND_DIR/data/manuals/摩托车发动机维修手册.pdf"
PYTHON_EXE="${PYTHON:-python3}"
PIP_INDEX="${PIP_INDEX_URL:-https://pypi.tuna.tsinghua.edu.cn/simple}"
NPM_REGISTRY_URL="${NPM_REGISTRY:-https://registry.npmmirror.com}"
SERVICE_NAME="${RAGSYS_SERVICE_NAME:-ragsys}"
SERVICE_USER="${RAGSYS_SERVICE_USER:-$(id -un)}"

info() {
  echo "[init] $*"
}

warn() {
  echo "[init] WARN: $*" >&2
}

die() {
  echo "[init] ERROR: $*" >&2
  exit 1
}

command_exists() {
  command -v "$1" >/dev/null 2>&1
}

sudo_cmd() {
  if [ "$(id -u)" -eq 0 ]; then
    "$@"
  else
    sudo "$@"
  fi
}

require_file() {
  [ -f "$1" ] || die "缺少文件: $1"
}

require_dir() {
  [ -d "$1" ] || die "缺少目录: $1"
}

print_host_info() {
  info "项目目录: $ROOT_DIR"
  info "系统: $(uname -s) $(uname -m)"
  if [ -f /etc/os-release ]; then
    # shellcheck disable=SC1091
    . /etc/os-release
    info "发行版: ${PRETTY_NAME:-unknown}"
  fi
}

install_system_deps() {
  if [ "${RAGSYS_INSTALL_SYSTEM_DEPS:-0}" != "1" ]; then
    info "跳过系统依赖安装；如需自动安装，执行 RAGSYS_INSTALL_SYSTEM_DEPS=1 ./init_venv.sh"
    return 0
  fi

  local packages=(
    git
    gcc
    gcc-c++
    make
    cmake
    python3
    python3-devel
    python3-pip
    sqlite
    sqlite-devel
    curl
    tar
  )

  if command_exists dnf; then
    info "使用 dnf 安装系统依赖"
    sudo_cmd dnf install -y "${packages[@]}"
  elif command_exists yum; then
    info "使用 yum 安装系统依赖"
    sudo_cmd yum install -y "${packages[@]}"
  else
    die "未找到 dnf/yum。请手动安装：${packages[*]}"
  fi
}

check_required_commands() {
  command_exists "$PYTHON_EXE" || die "未找到 Python: $PYTHON_EXE"
  command_exists cmake || die "未找到 cmake。银河麒麟可执行：sudo dnf install -y cmake 或 sudo yum install -y cmake"
  command_exists gcc || warn "未找到 gcc，编译 llama.cpp 可能失败"
  command_exists g++ || warn "未找到 g++，编译 llama.cpp 可能失败"
}

install_backend() {
  info "初始化后端虚拟环境: $BACKEND_DIR/.venv"
  require_file "$BACKEND_DIR/requirements.txt"
  "$PYTHON_EXE" -m venv "$BACKEND_DIR/.venv"
  "$BACKEND_DIR/.venv/bin/pip" install --upgrade pip -i "$PIP_INDEX"
  "$BACKEND_DIR/.venv/bin/pip" install -r "$BACKEND_DIR/requirements.txt" -i "$PIP_INDEX"
}

build_llama() {
  if [ "${RAGSYS_SKIP_LLAMA_BUILD:-0}" = "1" ]; then
    info "跳过 llama.cpp 编译"
    return 0
  fi

  require_dir "$LLAMA_DIR"
  if [ -x "$LLAMA_DIR/build/bin/llama-server" ] && [ "${RAGSYS_FORCE_LLAMA_BUILD:-0}" != "1" ]; then
    info "llama-server 已存在，跳过编译: $LLAMA_DIR/build/bin/llama-server"
    "$LLAMA_DIR/build/bin/llama-server" --version || true
    return 0
  fi

  command_exists cmake || die "未找到 cmake，请先安装 cmake"
  command_exists make || warn "未找到 make；如果 CMake 使用 Ninja/其他生成器可忽略"

  info "编译 llama.cpp"
  cmake -S "$LLAMA_DIR" -B "$LLAMA_DIR/build" -DCMAKE_BUILD_TYPE=Release
  cmake --build "$LLAMA_DIR/build" -j"$(nproc)"
  "$LLAMA_DIR/build/bin/llama-server" --version
}

install_frontend() {
  if [ "${RAGSYS_SKIP_FRONTEND:-0}" = "1" ]; then
    info "跳过前端依赖安装"
    return 0
  fi

  require_file "$FRONTEND_DIR/package.json"
  if ! command_exists npm; then
    if [ "${RAGSYS_FRONTEND_REQUIRED:-0}" = "1" ]; then
      die "未找到 npm，无法安装前端依赖"
    fi
    warn "未找到 npm，跳过前端依赖安装；可使用 frontend/standalone.html 免构建演示页。生产 Vue 前端建议安装 Node.js 20/22 LTS。"
    return 0
  fi

  info "安装前端依赖，registry=$NPM_REGISTRY_URL"
  if ! (cd "$FRONTEND_DIR" && npm install --registry="$NPM_REGISTRY_URL" --no-audit --no-fund); then
    if [ "${RAGSYS_FRONTEND_REQUIRED:-0}" = "1" ]; then
      die "前端依赖安装失败"
    fi
    warn "前端依赖安装失败；保留免构建演示页 frontend/standalone.html，可稍后重试 npm install"
  fi
}

prepare_data() {
  mkdir -p "$BACKEND_DIR/data/manuals" "$BACKEND_DIR/data/uploads" "$BACKEND_DIR/logs"
  if [ -f "$MANUAL_SOURCE" ] && [ ! -f "$MANUAL_TARGET" ]; then
    info "复制维修手册到后端数据目录"
    cp "$MANUAL_SOURCE" "$MANUAL_TARGET"
  fi
  require_file "$MANUAL_TARGET"
}

init_database() {
  info "初始化 SQLite"
  "$BACKEND_DIR/.venv/bin/python" "$BACKEND_DIR/app/scripts/init_db.py"

  if [ "${RAGSYS_SKIP_INGEST:-0}" = "1" ]; then
    info "跳过维修手册入库"
    return 0
  fi

  info "导入维修手册。若 embedding 服务未启动，将先保留 SQLite 关键词检索能力。"
  "$BACKEND_DIR/.venv/bin/python" "$BACKEND_DIR/app/scripts/ingest_manual.py" "$MANUAL_TARGET"
}

check_models() {
  require_dir "$MODELS_DIR"
  require_file "$MODELS_DIR/Qwen_Qwen2.5-VL-3B-Instruct-Q4_K_M.gguf"
  require_file "$MODELS_DIR/mmproj-model-f16.gguf"
  require_file "$MODELS_DIR/bge-small-q8-zh-v1.5.gguf"
}

install_systemd_service() {
  if [ "${RAGSYS_INSTALL_SYSTEMD:-0}" != "1" ]; then
    info "跳过 systemd 服务安装；如需安装，执行 RAGSYS_INSTALL_SYSTEMD=1 ./init_venv.sh"
    return 0
  fi

  command_exists systemctl || die "未找到 systemctl，无法安装 systemd 服务"

  local service_file="/etc/systemd/system/${SERVICE_NAME}.service"
  info "安装 systemd 服务: $service_file"

  local tmp_file
  tmp_file="$(mktemp)"
  cat >"$tmp_file" <<EOF
[Unit]
Description=RAGSYS Backend with llama.cpp Services
After=network.target

[Service]
Type=simple
User=${SERVICE_USER}
WorkingDirectory=${ROOT_DIR}
Environment=RAGSYS_AUTO_START_MODELS=1
Environment=RAGSYS_BACKEND_RELOAD=0
ExecStart=${ROOT_DIR}/backend/run_backend.sh
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

  sudo_cmd install -m 0644 "$tmp_file" "$service_file"
  rm -f "$tmp_file"
  sudo_cmd systemctl daemon-reload
  sudo_cmd systemctl enable "$SERVICE_NAME"
  info "systemd 服务已安装。启动命令：sudo systemctl start $SERVICE_NAME"
}

main() {
  cd "$ROOT_DIR"
  print_host_info

  install_system_deps
  check_required_commands
  check_models
  install_backend
  build_llama
  install_frontend
  prepare_data
  init_database
  install_systemd_service

  chmod +x "$BACKEND_DIR/run_backend.sh" "$BACKEND_DIR/run_llm.sh" "$BACKEND_DIR/run_embed.sh"

  info "初始化完成"
  echo ""
  echo "启动整个系统："
  echo "  ./backend/run_backend.sh"
  echo ""
  echo "免构建前端："
  echo "  cd frontend && python3 -m http.server 5173"
  echo "  http://127.0.0.1:5173/standalone.html?api=http://127.0.0.1:8000"
  echo ""
  echo "Vue/Vite 前端："
  echo "  cd frontend && npm run dev"
  echo ""
  echo "安装为 systemd 服务："
  echo "  RAGSYS_INSTALL_SYSTEMD=1 ./init_venv.sh"
  echo "  sudo systemctl start $SERVICE_NAME"
}

main "$@"
