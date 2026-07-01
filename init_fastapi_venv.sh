#!/usr/bin/env bash

set -e

# 用法：./init_fastapi_venv.sh 项目名称 [Python解释器路径]
# 示例：./init_fastapi_venv.sh myproject python3.11
PROJECT_NAME=$1
PYTHON_EXE=${2:-python3}   # 默认使用 python3

if [ -z "$PROJECT_NAME" ]; then
    echo "用法: ./init_fastapi_venv.sh 项目名称 [Python解释器路径]"
    exit 1
fi

echo "正在创建项目: $PROJECT_NAME (使用 $PYTHON_EXE)"

# 1. 创建项目目录
mkdir -p "$PROJECT_NAME"
cd "$PROJECT_NAME"

# 2. 创建虚拟环境
echo "创建虚拟环境..."
$PYTHON_EXE -m venv venv

# 3. 激活虚拟环境并安装依赖
echo "安装依赖 (fastapi, uvicorn, pydantic-settings)..."
source venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn pydantic-settings
deactivate

# 4. 创建目录结构
echo "创建目录结构..."
mkdir -p app/api/v1
mkdir -p app/core
mkdir -p app/service

touch app/__init__.py
touch app/api/__init__.py
touch app/api/v1/__init__.py
touch app/core/__init__.py
touch app/service/__init__.py

# 5. 生成 main.py
cat > main.py << 'EOF'
from fastapi import FastAPI
from app.api.v1.router import router

app = FastAPI(title="FastAPI Project")

@app.get("/")
async def root():
    return {"message": "hello fastapi"}

app.include_router(router, prefix="/api/v1")
EOF

# 6. 生成 run.py（可直接运行）
cat > run.py << 'EOF'
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
EOF

# 7. 生成 config.py
cat > app/core/config.py << 'EOF'
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "FastAPI Project"

settings = Settings()
EOF

# 8. 生成 router
cat > app/api/v1/router.py << 'EOF'
from fastapi import APIRouter

router = APIRouter()

@router.get("/ping")
async def ping():
    return {"msg": "pong"}
EOF

# 9. 生成 README
cat > README.md << EOF
# $PROJECT_NAME

FastAPI 项目，使用 venv 管理虚拟环境。

## 启动方式

1. 激活虚拟环境：
   \`\`\`
   source venv/bin/activate
   \`\`\`
2. 运行项目：
   \`\`\`
   python run.py
   \`\`\`
   或直接使用虚拟环境中的 python：
   \`\`\`
   ./venv/bin/python run.py
   \`\`\`
EOF

echo "项目创建成功！"
echo ""
echo "进入项目目录："
echo "  cd $PROJECT_NAME"
echo "激活虚拟环境并运行："
echo "  source venv/bin/activate"
echo "  python run.py"