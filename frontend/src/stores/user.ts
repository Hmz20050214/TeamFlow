/**
 * 用户状态管理 (Pinia)
 * 管理当前登录用户信息、令牌、权限角色
 */
import { defineStore } from "pinia";
import { ref, computed } from "vue";
import type { UserInfo } from "@/api/auth";

export const useUserStore = defineStore("user", () => {
  // ---------- 状态 ----------
  const token = ref<string>(localStorage.getItem("access_token") || "");
  const refreshToken = ref<string>(localStorage.getItem("refresh_token") || "");
  const userInfo = ref<UserInfo | null>(null);

  // ---------- 计算属性 ----------
  const isLoggedIn = computed(() => !!token.value);
  const userId = computed(() => userInfo.value?.id);
  const userRole = computed(() => userInfo.value?.role || "user");

  // ---------- 方法 ----------
  function setToken(access: string, refresh: string) {
    token.value = access;
    refreshToken.value = refresh;
    localStorage.setItem("access_token", access);
    localStorage.setItem("refresh_token", refresh);
  }

  function setUserInfo(info: UserInfo) {
    userInfo.value = info;
  }

  function logout() {
    token.value = "";
    refreshToken.value = "";
    userInfo.value = null;
    localStorage.clear();
  }

  return {
    token,
    refreshToken,
    userInfo,
    isLoggedIn,
    userId,
    userRole,
    setToken,
    setUserInfo,
    logout,
  };
});

// 类型占位（阶段二实现完整类型定义）
export type { UserInfo };
