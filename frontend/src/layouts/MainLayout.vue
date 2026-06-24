<template>
  <div class="main-layout">
    <!-- 侧边栏 -->
    <aside class="sidebar">
      <div class="sidebar-logo">
        <router-link to="/dashboard" class="logo-link">
          <span class="logo-text">TeamFlow</span>
        </router-link>
      </div>

      <nav class="sidebar-nav">
        <router-link to="/dashboard" class="nav-item">
          <el-icon :size="18"><DataBoard /></el-icon>
          <span>工作台</span>
        </router-link>

        <!-- 项目列表 -->
        <div class="nav-section">
          <div class="nav-section-header">
            <span>我的项目</span>
            <el-button link class="add-project-btn" @click="showCreateProject = true">
              <el-icon :size="14"><Plus /></el-icon>
            </el-button>
          </div>
          <router-link
            v-for="project in projects"
            :key="project.id"
            :to="`/project/${project.id}/board`"
            class="nav-item nav-project"
          >
            <span class="project-dot" :style="{ backgroundColor: '#0066cc' }"></span>
            <span class="project-name">{{ project.name }}</span>
          </router-link>
        </div>
      </nav>

      <div class="sidebar-footer">
        <router-link to="/profile" class="nav-item">
          <el-icon :size="18"><User /></el-icon>
          <span>个人中心</span>
        </router-link>
      </div>
    </aside>

    <!-- 主内容区 -->
    <div class="main-area">
      <header class="top-bar">
        <div class="top-bar-left">
          <el-breadcrumb separator="/">
            <el-breadcrumb-item v-for="(item, idx) in breadcrumbs" :key="idx" :to="item.to">
              {{ item.title }}
            </el-breadcrumb-item>
          </el-breadcrumb>
        </div>

        <div class="top-bar-right">
          <!-- 通知按钮 -->
          <el-popover placement="bottom-end" :width="360" trigger="click">
            <template #reference>
              <el-badge :value="unreadCount" :max="99" :hidden="unreadCount === 0" class="notification-badge">
                <el-button link class="top-bar-btn">
                  <el-icon :size="20"><Bell /></el-icon>
                </el-button>
              </el-badge>
            </template>
            <div class="notification-popover">
              <div class="notification-header">
                <span>通知</span>
                <el-button link type="primary" @click="handleMarkAllRead" v-if="unreadCount > 0">全部已读</el-button>
              </div>
              <div class="notification-list">
                <div v-for="item in notifications" :key="item.id" class="notification-item" :class="{ unread: !item.is_read }" @click="handleNotificationClick(item)">
                  <div class="notif-title">{{ item.title }}</div>
                  <div class="notif-time">{{ formatDate(item.create_time) }}</div>
                </div>
                <el-empty v-if="notifications.length === 0" description="暂无通知" :image-size="40" />
              </div>
            </div>
          </el-popover>

          <!-- 用户菜单 -->
          <el-dropdown trigger="click">
            <span class="user-avatar">
              <el-avatar :size="28" icon="UserFilled" />
              <span class="username">{{ userStore.userInfo?.username || "用户" }}</span>
              <el-icon :size="12"><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="$router.push('/profile')">
                  <el-icon><User /></el-icon> 个人中心
                </el-dropdown-item>
                <el-dropdown-item divided @click="handleLogout">
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="main-content">
        <router-view />
      </main>
    </div>

    <!-- 创建项目对话框 -->
    <el-dialog v-model="showCreateProject" title="新建项目" width="480px" :close-on-click-modal="false">
      <el-form :model="createForm" label-position="top">
        <el-form-item label="项目名称" required>
          <el-input v-model="createForm.name" placeholder="输入项目名称" maxlength="100" size="large" />
        </el-form-item>
        <el-form-item label="项目描述">
          <el-input v-model="createForm.description" type="textarea" :rows="3" placeholder="简要描述项目目标" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateProject = false">取消</el-button>
        <el-button @click="showAiGenerator = true" type="warning" plain>
          <el-icon><MagicStick /></el-icon> AI 智能生成
        </el-button>
        <el-button type="primary" @click="handleCreateProject" :loading="creating">创建</el-button>
      </template>
    </el-dialog>

    <!-- AI 项目生成器 -->
    <AiProjectGenerator v-model:visible="showAiGenerator" @apply="handleAiApply" />

    <!-- AI 全局助手悬浮窗 -->
    <AiChat />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, computed, defineAsyncComponent } from "vue";
import { useRouter, useRoute } from "vue-router";
import { useUserStore } from "@/stores/user";
import { ElMessage } from "element-plus";
import { DataBoard, User, Bell, Plus, ArrowDown, SwitchButton, MagicStick } from "@element-plus/icons-vue";
import { getProjectListApi, createProjectApi, type ProjectInfo } from "@/api/project";
import { getNotificationsApi, getUnreadCountApi, markAllReadApi, type NotificationInfo } from "@/api/notification";
import { logoutApi } from "@/api/auth";
import { formatDate } from "@/utils";

const AiProjectGenerator = defineAsyncComponent(() => import("@/components/AiProjectGenerator.vue"));
const AiChat = defineAsyncComponent(() => import("@/components/AiChat.vue"));

const router = useRouter();
const route = useRoute();
const userStore = useUserStore();

// 项目列表
const projects = ref<ProjectInfo[]>([]);
const showCreateProject = ref(false);
const creating = ref(false);
const createForm = reactive({ name: "", description: "" });
const showAiGenerator = ref(false);

// AI 生成项目后，将任务列表带入创建流程
function handleAiApply(tasks: string[]) {
  showAiGenerator.value = false;
  createForm.name = createForm.name || "AI 生成项目";
  if (!createForm.description) {
    createForm.description = tasks.slice(0, 5).map((t) => `- ${t}`).join("\n");
  }
  showCreateProject.value = true;
}

// 通知
const notifications = ref<NotificationInfo[]>([]);
const unreadCount = ref(0);

// 面包屑
const breadcrumbs = computed(() => {
  const crumbs: { title: string; to?: any }[] = [];
  if (route.path.startsWith("/dashboard")) crumbs.push({ title: "工作台", to: "/dashboard" });
  if (route.path.includes("/project/")) {
    const pid = route.params.projectId;
    if (route.path.includes("/board")) crumbs.push({ title: "看板" });
    if (route.path.includes("/list")) crumbs.push({ title: "任务列表" });
    if (route.path.includes("/stats")) crumbs.push({ title: "数据驾驶舱" });
    if (route.path.includes("/gantt")) crumbs.push({ title: "甘特图" });
    if (route.path.includes("/calendar")) crumbs.push({ title: "日历视图" });
    if (route.path.includes("/members")) crumbs.push({ title: "成员管理" });
    if (route.path.includes("/files")) crumbs.push({ title: "文件管理" });
  }
  if (route.path.includes("/profile")) crumbs.push({ title: "个人中心" });
  return crumbs;
});

async function fetchProjects() {
  try {
    const res = await getProjectListApi({ page: 1, page_size: 50 });
    projects.value = res.data.items;
  } catch { /* 静默处理 */ }
}

async function fetchNotifications() {
  try {
    const [notifRes, countRes] = await Promise.all([
      getNotificationsApi({ page: 1, page_size: 5, unread_only: false }),
      getUnreadCountApi(),
    ]);
    notifications.value = notifRes.data.items;
    unreadCount.value = countRes.data.count;
  } catch { /* 静默处理 */ }
}

async function handleCreateProject() {
  if (!createForm.name.trim()) return;
  creating.value = true;
  try {
    const res = await createProjectApi({ name: createForm.name, description: createForm.description });
    ElMessage.success("项目创建成功");
    showCreateProject.value = false;
    createForm.name = "";
    createForm.description = "";
    await fetchProjects();
    router.push(`/project/${res.data.id}/board`);
  } catch { /* 错误已在拦截器处理 */ }
  finally { creating.value = false; }
}

async function handleMarkAllRead() {
  await markAllReadApi();
  unreadCount.value = 0;
  notifications.value.forEach((n) => (n.is_read = true));
}

function handleNotificationClick(item: NotificationInfo) {
  // 后续可按通知类型跳转
  if (item.related_id) {
    router.push(`/project/${item.related_id}/board`);
  }
}

function handleLogout() {
  logoutApi().finally(() => {
    userStore.logout();
    ElMessage.success("已退出登录");
    router.push("/login");
  });
}

onMounted(() => {
  fetchProjects();
  fetchNotifications();
});
</script>

<style lang="scss" scoped>
.main-layout {
  display: flex;
  height: 100vh;
  background-color: #f5f5f7;
}

/* 侧边栏 */
.sidebar {
  width: 240px;
  background-color: #1d1d1f;
  color: #ffffff;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  overflow-y: auto;

  .sidebar-logo {
    padding: 0 20px;
    height: 52px;
    display: flex;
    align-items: center;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);

    .logo-link {
      color: #ffffff;
      text-decoration: none;
    }

    .logo-text {
      font-size: 21px;
      font-weight: 600;
      letter-spacing: -0.374px;
    }
  }

  .sidebar-nav {
    flex: 1;
    padding: 12px 0;
    overflow-y: auto;
  }

  .nav-section {
    margin-top: 8px;

    .nav-section-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 8px 20px;
      font-size: 11px;
      font-weight: 600;
      color: #7a7a7a;
      text-transform: uppercase;
      letter-spacing: 0.5px;

      .add-project-btn {
        color: #7a7a7a;
        &:hover { color: #ffffff; }
      }
    }
  }

  .nav-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 20px;
    color: #cccccc;
    text-decoration: none;
    font-size: 14px;
    transition: all 0.15s ease;

    &:hover, &.router-link-active {
      color: #ffffff;
      background-color: rgba(255, 255, 255, 0.08);
    }
  }

  .nav-project {
    padding: 6px 20px 6px 28px;
    font-size: 13px;

    .project-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      flex-shrink: 0;
    }

    .project-name {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  .sidebar-footer {
    border-top: 1px solid rgba(255, 255, 255, 0.08);
    padding: 8px 0;
  }
}

/* 顶部栏 */
.top-bar {
  height: 52px;
  background-color: rgba(245, 245, 247, 0.8);
  backdrop-filter: saturate(180%) blur(20px);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  border-bottom: 1px solid #e0e0e0;
  flex-shrink: 0;
  z-index: 10;

  .top-bar-right {
    display: flex;
    align-items: center;
    gap: 16px;
  }

  .top-bar-btn {
    color: #1d1d1f;
    padding: 6px;
    border-radius: 50%;
    &:hover { background: rgba(0, 0, 0, 0.04); }
  }

  .user-avatar {
    display: flex;
    align-items: center;
    gap: 6px;
    cursor: pointer;
    font-size: 14px;
    color: #1d1d1f;
  }
}

.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.main-content {
  flex: 1;
  overflow-y: auto;
  padding: 24px;
}

/* 通知弹出框 */
.notification-popover {
  .notification-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
    font-size: 17px;
    font-weight: 600;
  }

  .notification-list {
    max-height: 300px;
    overflow-y: auto;
  }

  .notification-item {
    padding: 10px 0;
    border-bottom: 1px solid #f0f0f0;
    cursor: pointer;
    border-radius: 8px;
    padding: 10px;
    transition: background 0.15s;

    &:hover { background: #f5f5f7; }
    &.unread {
      .notif-title { font-weight: 600; }
      &::before {
        content: "";
        display: inline-block;
        width: 6px;
        height: 6px;
        background: #0066cc;
        border-radius: 50%;
        margin-right: 6px;
        vertical-align: middle;
      }
    }

    .notif-title { font-size: 14px; color: #1d1d1f; }
    .notif-time { font-size: 12px; color: #7a7a7a; margin-top: 2px; }
  }
}
</style>
