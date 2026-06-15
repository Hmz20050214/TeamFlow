/**
 * 认证相关 API 接口
 */
import request from "@/utils/request";

// 用户信息类型
export interface UserInfo {
  id: number;
  username: string;
  email: string;
  role: string;
  avatar?: string;
  is_active: boolean;
  skill_tags?: string;  // JSON数组字符串，如 '["Python","Vue","Docker"]'
}

// 登录参数
export interface LoginParams {
  username: string;
  password: string;
}

// 注册参数
export interface RegisterParams {
  username: string;
  email: string;
  password: string;
  confirm_password: string;
}

// 令牌响应
export interface TokenData {
  access_token: string;
  refresh_token: string;
  user: UserInfo;
}

/** 用户登录 */
export function loginApi(data: LoginParams) {
  return request.post<any, { data: TokenData }>("/auth/login", data);
}

/** 用户注册 */
export function registerApi(data: RegisterParams) {
  return request.post<any, { data: TokenData }>("/auth/register", data);
}

/** 刷新令牌 */
export function refreshTokenApi(refresh_token: string) {
  return request.post<any, { data: { access_token: string } }>("/auth/refresh", {
    refresh_token,
  });
}

/** 登出 */
export function logoutApi() {
  return request.post("/auth/logout");
}

/** 获取当前用户信息 */
export function getUserInfoApi() {
  return request.get<any, { data: UserInfo }>("/auth/me");
}

/** 更新个人技能标签 */
export function updateSkillTagsApi(skill_tags: string[]) {
  return request.put<any, { data: UserInfo }>("/auth/me/skill-tags", { skill_tags });
}
