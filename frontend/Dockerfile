# ============================================================
# TeamFlow 前端 Dockerfile — Vue 3 + Vite → Nginx
# ============================================================

# ---------- 构建阶段 ----------
FROM node:20-alpine AS builder

WORKDIR /app

# 利用 Docker 缓存层：先复制依赖文件
COPY package.json package-lock.json* ./
RUN npm ci --silent

# 复制源码并构建
COPY . .
RUN npm run build


# ---------- 运行阶段 ----------
FROM nginx:1.25-alpine

# 复制 Nginx 配置
COPY nginx.conf /etc/nginx/conf.d/default.conf

# 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD wget -qO- http://localhost:80/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
