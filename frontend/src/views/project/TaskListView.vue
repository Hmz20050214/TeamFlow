<template>
  <div class="task-list-page">
    <div class="page-header">
      <h2>任务列表</h2>
      <div class="header-actions">
        <el-input v-model="keyword" placeholder="搜索任务..." :prefix-icon="Search" clearable size="default" class="search-inp" @input="loadTasks" />
        <el-button type="primary" @click="showCreate = true">
          <el-icon><Plus /></el-icon> 新建任务
        </el-button>
      </div>
    </div>

    <!-- 筛选 -->
    <div class="filter-bar">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" @change="loadTasks">
        <el-option label="待办" value="todo" /><el-option label="进行中" value="in_progress" />
        <el-option label="审核中" value="in_review" /><el-option label="已完成" value="done" />
      </el-select>
      <el-select v-model="filterPriority" placeholder="优先级" clearable size="small" @change="loadTasks">
        <el-option label="紧急" value="urgent" /><el-option label="高" value="high" />
        <el-option label="中" value="medium" /><el-option label="低" value="low" />
      </el-select>
      <el-select v-model="filterBoard" placeholder="看板列" clearable size="small" @change="loadTasks">
        <el-option v-for="b in boards" :key="b.id" :label="b.name" :value="b.id" />
      </el-select>
    </div>

    <!-- 任务表格 -->
    <el-table :data="tasks" v-loading="loading" stripe style="width: 100%" @row-click="openDetail">
      <el-table-column prop="id" label="ID" width="60" />
      <el-table-column prop="title" label="标题" min-width="250">
        <template #default="{ row }">
          <span class="task-title-link">{{ row.title }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="优先级" width="80">
        <template #default="{ row }">
          <span :class="['priority', row.priority]">{{ priorityLabel(row.priority) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="截止日期" width="120">
        <template #default="{ row }">{{ row.due_date ? formatDate(row.due_date, 'YYYY-MM-DD') : '-' }}</template>
      </el-table-column>
      <el-table-column label="标签" width="150">
        <template #default="{ row }">
          <el-tag v-for="tag in (row.tags || [])" :key="tag" size="small" style="margin-right: 2px;">{{ tag }}</el-tag>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      v-if="total > pageSize"
      v-model:current-page="page"
      :page-size="pageSize"
      :total="total"
      layout="prev, pager, next"
      @current-change="loadTasks"
      style="margin-top: 20px; justify-content: center;"
    />

    <!-- 任务详情弹窗 -->
    <TaskDetailDialog v-model:visible="showDetail" :task-id="selectedId" :project-id="projectId" @updated="loadTasks" />

    <!-- 新建任务 -->
    <el-dialog v-model="showCreate" title="新建任务" width="480px">
      <el-form :model="createForm" label-position="top">
        <el-form-item label="所属看板列">
          <el-select v-model="createForm.board_id" placeholder="选择列">
            <el-option v-for="b in boards" :key="b.id" :label="b.name" :value="b.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="标题" required>
          <el-input v-model="createForm.title" maxlength="200" size="large" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createForm.description" type="textarea" :rows="3" />
        </el-form-item>
        <el-form-item label="优先级">
          <el-radio-group v-model="createForm.priority">
            <el-radio-button value="low">低</el-radio-button>
            <el-radio-button value="medium">中</el-radio-button>
            <el-radio-button value="high">高</el-radio-button>
            <el-radio-button value="urgent">紧急</el-radio-button>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreate = false">取消</el-button>
        <el-button type="primary" @click="handleCreate" :loading="creating">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue";
import { useRoute } from "vue-router";
import { ElMessage } from "element-plus";
import { Search, Plus } from "@element-plus/icons-vue";
import { getBoardsApi, type BoardInfo } from "@/api/project";
import { filterTasksApi, createTaskApi, type TaskSimpleInfo } from "@/api/task";
import { formatDate } from "@/utils";
import TaskDetailDialog from "./TaskDetailDialog.vue";

const route = useRoute();
const projectId = Number(route.params.projectId);

const tasks = ref<TaskSimpleInfo[]>([]);
const boards = ref<BoardInfo[]>([]);
const loading = ref(false);
const keyword = ref("");
const filterStatus = ref("");
const filterPriority = ref("");
const filterBoard = ref<number | "">("");
const page = ref(1);
const pageSize = ref(20);
const total = ref(0);

const showDetail = ref(false);
const selectedId = ref(0);
const showCreate = ref(false);
const creating = ref(false);
const createForm = reactive({ board_id: null as number | null, title: "", description: "", priority: "medium" });

async function loadTasks() {
  loading.value = true;
  try {
    const params: any = { page: page.value, page_size: pageSize.value };
    if (keyword.value) params.keyword = keyword.value;
    if (filterStatus.value) params.status = filterStatus.value;
    if (filterPriority.value) params.priority = filterPriority.value;
    if (filterBoard.value) params.board_id = filterBoard.value;
    const res = await filterTasksApi(projectId, params);
    tasks.value = res.data.items;
    total.value = res.data.total;
  } catch { } finally { loading.value = false; }
}

function openDetail(row: TaskSimpleInfo) {
  selectedId.value = row.id;
  showDetail.value = true;
}

async function handleCreate() {
  if (!createForm.title.trim()) return;
  creating.value = true;
  try {
    await createTaskApi(projectId, createForm);
    ElMessage.success("任务创建成功");
    showCreate.value = false;
    createForm.title = "";
    await loadTasks();
  } catch { } finally { creating.value = false; }
}

function statusType(status: string) {
  const map: any = { todo: "info", in_progress: "", in_review: "warning", done: "success" };
  return map[status] || "info";
}
function statusLabel(status: string) {
  const map: any = { todo: "待办", in_progress: "进行中", in_review: "审核中", done: "已完成" };
  return map[status] || status;
}
function priorityLabel(p: string) {
  const map: any = { urgent: "紧急", high: "高", medium: "中", low: "低" };
  return map[p] || p;
}

onMounted(async () => {
  const [boardRes] = await Promise.all([
    getBoardsApi(projectId),
    loadTasks(),
  ]);
  boards.value = boardRes.data;
});
</script>

<style lang="scss" scoped>
.task-list-page {
  max-width: 1200px;
}
.page-header {
  display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;
  h2 { font-size: 28px; font-weight: 600; color: #1d1d1f; }
  .header-actions { display: flex; gap: 8px; .search-inp { width: 200px; } }
}
.filter-bar { display: flex; gap: 8px; margin-bottom: 16px; }
.task-title-link { color: #0066cc; cursor: pointer; &:hover { text-decoration: underline; } }
.priority {
  font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 4px;
  &.urgent { color: #ff3b30; background: #ffebea; }
  &.high { color: #ff9500; background: #fff3e0; }
  &.medium { color: #007aff; background: #e8f0fe; }
  &.low { color: #34c759; background: #e8f8ed; }
}
</style>
