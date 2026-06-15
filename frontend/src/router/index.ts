/**
 * Vue Router 路由配置 — 动态路由 + 权限守卫
 */
import { createRouter, createWebHistory, type RouteRecordRaw } from "vue-router";

const publicRoutes: RouteRecordRaw[] = [
  { path: "/login", name: "Login", component: () => import("@/views/login/index.vue"), meta: { title: "登录", requiresAuth: false } },
  { path: "/register", name: "Register", component: () => import("@/views/register/index.vue"), meta: { title: "注册", requiresAuth: false } },
];

const protectedRoutes: RouteRecordRaw[] = [
  {
    path: "/",
    name: "Layout",
    component: () => import("@/layouts/MainLayout.vue"),
    redirect: "/dashboard",
    children: [
      // 工作台
      { path: "dashboard", name: "Dashboard", component: () => import("@/views/dashboard/index.vue"), meta: { title: "工作台" } },
      // 项目看板
      { path: "project/:projectId/board", name: "ProjectBoard", component: () => import("@/views/project/BoardView.vue"), meta: { title: "看板" } },
      // 任务列表
      { path: "project/:projectId/list", name: "TaskList", component: () => import("@/views/project/TaskListView.vue"), meta: { title: "任务列表" } },
      // 成员管理
      { path: "project/:projectId/members", name: "Members", component: () => import("@/views/project/MembersView.vue"), meta: { title: "成员管理" } },
      // 文件管理
      { path: "project/:projectId/files", name: "Files", component: () => import("@/views/project/FilesView.vue"), meta: { title: "文件管理" } },
      // 数据驾驶舱
      { path: "project/:projectId/stats", name: "ProjectStats", component: () => import("@/views/project/DashboardView.vue"), meta: { title: "数据驾驶舱" } },
      // 甘特图
      { path: "project/:projectId/gantt", name: "Gantt", component: () => import("@/views/project/GanttView.vue"), meta: { title: "甘特图" } },
      // 日历视图
      { path: "project/:projectId/calendar", name: "Calendar", component: () => import("@/views/project/CalendarView.vue"), meta: { title: "日历视图" } },
      // 个人中心
      { path: "profile", name: "Profile", component: () => import("@/views/profile/index.vue"), meta: { title: "个人中心" } },
    ],
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes: [...publicRoutes, ...protectedRoutes],
});

router.beforeEach((to, _from, next) => {
  document.title = `${to.meta.title || "TeamFlow"} - TeamFlow`;
  const token = localStorage.getItem("access_token");
  if (to.meta.requiresAuth !== false && !token) {
    next({ name: "Login", query: { redirect: to.fullPath } });
  } else if ((to.name === "Login" || to.name === "Register") && token) {
    next({ name: "Dashboard" });
  } else {
    next();
  }
});

export default router;
