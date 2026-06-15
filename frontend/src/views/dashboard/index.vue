<template>
  <div class="dashboard-page">
    <div class="page-title">
      <h2>工作台</h2>
      <p>欢迎回来，{{ userStore.userInfo?.username || "用户" }}</p>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-value">{{ stats.myTasks }}</div>
          <div class="stat-label">我的任务</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-value overdue">{{ stats.overdue }}</div>
          <div class="stat-label">逾期任务</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card">
          <div class="stat-value">{{ stats.projects }}</div>
          <div class="stat-label">参与项目</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card" @click="$router.push('/dashboard')">
          <div class="stat-value">{{ stats.unreadNotifications }}</div>
          <div class="stat-label">未读通知</div>
        </div>
      </el-col>
    </el-row>

    <!-- 项目列表 + 通知 -->
    <el-row :gutter="20" class="content-row">
      <el-col :span="16">
        <div class="panel">
          <div class="panel-header">
            <span>我的项目</span>
            <el-button link type="primary" @click="showCreateProject = true">
              <el-icon><Plus /></el-icon> 新建
            </el-button>
          </div>
          <div class="panel-body">
            <div v-if="projects.length > 0" class="project-list">
              <div v-for="p in projects" :key="p.id" class="project-item" @click="$router.push(`/project/${p.id}/board`)">
                <div class="project-info">
                  <div class="project-name">{{ p.name }}</div>
                  <div class="project-desc">{{ p.description || "暂无描述" }}</div>
                </div>
                <div class="project-stats">
                  <span>{{ p.member_count }} 成员</span>
                  <span>{{ p.task_count }} 任务</span>
                </div>
              </div>
            </div>
            <el-empty v-else description="暂无项目，创建一个开始协作吧">
              <el-button type="primary" @click="showCreateProject = true">创建项目</el-button>
            </el-empty>
          </div>
        </div>
      </el-col>

      <el-col :span="8">
        <div class="panel">
          <div class="panel-header">最新通知</div>
          <div class="panel-body">
            <div v-if="notifications.length > 0" class="notif-list">
              <div v-for="n in notifications" :key="n.id" class="notif-item">
                <div class="notif-title">{{ n.title }}</div>
                <div class="notif-time">{{ formatDate(n.create_time) }}</div>
              </div>
            </div>
            <el-empty v-else description="暂无通知" :image-size="40" />
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 创建项目弹窗 -->
    <el-dialog v-model="showCreateProject" title="新建项目" width="480px">
      <el-form :model="createForm" label-position="top">
        <el-form-item label="项目名称" required>
          <el-input v-model="createForm.name" placeholder="输入项目名称" maxlength="100" size="large" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createForm.description" type="textarea" :rows="3" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateProject = false">取消</el-button>
        <el-button type="primary" @click="handleCreateProject" :loading="creating">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue";
import { useRouter } from "vue-router";
import { useUserStore } from "@/stores/user";
import { ElMessage } from "element-plus";
import { Plus } from "@element-plus/icons-vue";
import { getProjectListApi, createProjectApi, type ProjectInfo } from "@/api/project";
import { getNotificationsApi } from "@/api/notification";
import { formatDate } from "@/utils";

const router = useRouter();
const userStore = useUserStore();

const projects = ref<ProjectInfo[]>([]);
const notifications = ref<any[]>([]);
const stats = reactive({ myTasks: 0, overdue: 0, projects: 0, unreadNotifications: 0 });

const showCreateProject = ref(false);
const creating = ref(false);
const createForm = reactive({ name: "", description: "" });

async function loadDashboard() {
  try {
    const [projRes, notifRes] = await Promise.all([
      getProjectListApi({ page: 1, page_size: 50 }),
      getNotificationsApi({ page: 1, page_size: 10, unread_only: false }),
    ]);
    projects.value = projRes.data.items;
    stats.projects = projRes.data.total;
    notifications.value = notifRes.data.items;
    stats.unreadNotifications = notifRes.data.items.filter((n: any) => !n.is_read).length;
    // 计算任务统计
    stats.myTasks = projRes.data.items.reduce((sum: number, p: ProjectInfo) => sum + p.task_count, 0);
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
    router.push(`/project/${res.data.id}/board`);
  } catch { } finally { creating.value = false; }
}

onMounted(loadDashboard);
</script>

<style lang="scss" scoped>
.dashboard-page { max-width: 1200px; }
.page-title { margin-bottom: 32px;
  h2 { font-size: 34px; font-weight: 600; color: #1d1d1f; letter-spacing: -0.374px; }
  p { font-size: 17px; color: #7a7a7a; margin-top: 4px; }
}
.stats-row { margin-bottom: 24px; }
.stat-card {
  background: #fff; border-radius: 18px; padding: 24px;
  border: 1px solid #e0e0e0; cursor: pointer; transition: all 0.15s ease;
  &:hover { transform: translateY(-2px); box-shadow: rgba(0,0,0,0.08) 0 4px 16px; }
  .stat-value { font-size: 40px; font-weight: 600; color: #1d1d1f; line-height: 1.1;
    &.overdue { color: #ff3b30; }
  }
  .stat-label { font-size: 14px; color: #7a7a7a; margin-top: 8px; }
}
.panel {
  background: #fff; border-radius: 18px; border: 1px solid #e0e0e0; overflow: hidden;
  .panel-header { display: flex; justify-content: space-between; align-items: center;
    font-size: 17px; font-weight: 600; color: #1d1d1f; padding: 20px 24px; border-bottom: 1px solid #f0f0f0; }
  .panel-body { padding: 16px 24px; min-height: 200px; }
}
.project-list {
  .project-item {
    display: flex; justify-content: space-between; align-items: center; padding: 14px 0;
    border-bottom: 1px solid #f0f0f0; cursor: pointer; transition: background 0.15s;
    &:hover { background: #fafafc; margin: 0 -24px; padding: 14px 24px; border-radius: 8px; }
    &:last-child { border-bottom: none; }
    .project-name { font-size: 15px; font-weight: 600; color: #1d1d1f; }
    .project-desc { font-size: 13px; color: #7a7a7a; margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 400px; }
    .project-stats { display: flex; gap: 12px; font-size: 13px; color: #7a7a7a; flex-shrink: 0; }
  }
}
.notif-list {
  .notif-item { padding: 8px 0; border-bottom: 1px solid #f0f0f0; cursor: pointer;
    &:last-child { border-bottom: none; }
    .notif-title { font-size: 14px; color: #1d1d1f; }
    .notif-time { font-size: 12px; color: #7a7a7a; margin-top: 2px; }
  }
}
</style>
