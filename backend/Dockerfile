# ============================================================
# TeamFlow 后端 Dockerfile — FastAPI + Uvicorn
# ============================================================
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖（gcc 用于编译 uvicorn 的 C 扩展）
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc curl && \
    rm -rf /var/lib/apt/lists/*

# 先复制 requirements 单独一层，利用 Docker 缓存
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制源码
COPY . .

EXPOSE 8000

# 启动
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
