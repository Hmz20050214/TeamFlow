/**
 * Axios 请求封装
 * - 统一请求/响应拦截
 * - 自动携带 JWT 令牌
 * - 401 自动刷新 token
 * - 统一错误提示
 */
import axios, { type AxiosInstance, type AxiosResponse, type InternalAxiosRequestConfig } from "axios";
import { ElMessage } from "element-plus";

// 创建 Axios 实例
const request: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api/v1",
  timeout: 60000,
  headers: {
    "Content-Type": "application/json",
  },
});

// 刷新 token 的锁，防止并发请求多次刷新
let isRefreshing = false;
let pendingRequests: Array<(token: string) => void> = [];

// ---------- 请求拦截器 ----------
request.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem("access_token");
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// ---------- 响应拦截器 ----------
request.interceptors.response.use(
  (response: AxiosResponse) => {
    const { data } = response;
    // 统一处理业务错误码
    if (data.code && data.code !== 200 && data.code !== 201) {
      ElMessage.error(data.message || "请求失败");
      return Promise.reject(new Error(data.message));
    }
    return data;
  },
  async (error) => {
    if (error.response) {
      const { status } = error.response;

      // 401 未授权 → 尝试刷新 token
      if (status === 401) {
        const refreshToken = localStorage.getItem("refresh_token");
        if (refreshToken && !isRefreshing) {
          isRefreshing = true;
          try {
            const res = await axios.post("/api/v1/auth/refresh", {
              refresh_token: refreshToken,
            });
            const newAccessToken = res.data.data.access_token;
            localStorage.setItem("access_token", newAccessToken);
            // 重放之前因 401 挂起的请求
            pendingRequests.forEach((cb) => cb(newAccessToken));
            pendingRequests = [];
            // 重试当前请求
            if (error.config) {
              error.config.headers.Authorization = `Bearer ${newAccessToken}`;
              return request(error.config);
            }
          } catch {
            // 刷新失败，清除令牌跳转登录
            localStorage.clear();
            window.location.href = "/login";
          } finally {
            isRefreshing = false;
          }
        } else if (isRefreshing) {
          // 正在刷新中，将当前请求挂起
          return new Promise((resolve) => {
            pendingRequests.push((token: string) => {
              if (error.config) {
                error.config.headers.Authorization = `Bearer ${token}`;
                resolve(request(error.config));
              }
            });
          });
        } else {
          // 无 refresh_token，直接跳转登录
          localStorage.clear();
          window.location.href = "/login";
        }
      } else if (status === 403) {
        ElMessage.error("无操作权限");
      } else if (status >= 500) {
        ElMessage.error("服务器异常，请稍后重试");
      }
    } else {
      ElMessage.error("网络异常，请检查网络连接");
    }
    return Promise.reject(error);
  }
);

export default request;
