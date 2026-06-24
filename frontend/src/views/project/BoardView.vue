<template>
  <div class="board-page">
    <!-- 顶部项目信息栏 -->
    <div class="project-header">
      <div class="project-info">
        <h2>{{ project?.name || "加载中..." }}</h2>
        <div class="project-meta">
          <span>{{ project?.member_count || 0 }} 成员</span>
          <span>{{ project?.task_count || 0 }} 任务</span>
        </div>
      </div>
      <div class="project-actions">
        <el-input v-model="filterKeyword" placeholder="搜索任务..." size="default" :prefix-icon="Search" clearable class="search-input" @input="handleSearch" />
        <el-button-group>
          <el-button :type="viewMode === 'board' ? 'primary' : ''" @click="$router.push(`/project/${projectId}/board`)">
            <el-icon><Grid /></el-icon>
          </el-button>
          <el-button :type="viewMode === 'list' ? 'primary' : ''" @click="$router.push(`/project/${projectId}/list`)">
            <el-icon><List /></el-icon>
          </el-button>
        </el-button-group>
        <el-dropdown trigger="click">
          <el-button>
            更多 <el-icon><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item @click="$router.push(`/project/${projectId}/stats`)">数据驾驶舱</el-dropdown-item>
              <el-dropdown-item @click="$router.push(`/project/${projectId}/gantt`)">甘特图</el-dropdown-item>
              <el-dropdown-item @click="$router.push(`/project/${projectId}/calendar`)">日历视图</el-dropdown-item>
              <el-dropdown-item @click="$router.push(`/project/${projectId}/members`)">成员管理</el-dropdown-item>
              <el-dropdown-item @click="$router.push(`/project/${projectId}/files`)">文件管理</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="filter-bar">
      <el-select v-model="filterStatus" placeholder="状态" clearable size="small" @change="loadBoard">
        <el-option label="待办" value="todo" />
        <el-option label="进行中" value="in_progress" />
        <el-option label="审核中" value="in_review" />
        <el-option label="已完成" value="done" />
      </el-select>
      <el-select v-model="filterPriority" placeholder="优先级" clearable size="small" @change="loadBoard">
        <el-option label="紧急" value="urgent" />
        <el-option label="高" value="high" />
        <el-option label="中" value="medium" />
        <el-option label="低" value="low" />
      </el-select>
      <el-select v-model="filterAssignee" placeholder="负责人" clearable size="small" @change="loadBoard">
        <el-option v-for="m in members" :key="m.user_id" :label="m.username" :value="m.user_id" />
      </el-select>
      <el-button size="small" @click="showAddBoard = true">
        <el-icon><Plus /></el-icon> 添加列
      </el-button>
    </div>

    <!-- 看板区域：横向滚动 -->
    <div class="board-container" v-loading="loading">
      <div class="board-wrapper">
        <div v-for="board in boards" :key="board.id" class="board-column" :style="{ borderTopColor: board.color }">
          <!-- 列头 -->
          <div class="column-header">
            <div class="column-title">
              <span class="color-dot" :style="{ backgroundColor: board.color }"></span>
              <span>{{ board.name }}</span>
              <span class="task-count">{{ getBoardTaskCount(board.id) }}</span>
            </div>
            <el-dropdown trigger="click">
              <el-button link size="small"><el-icon><MoreFilled /></el-icon></el-button>
              <template #dropdown>
                <el-dropdown-item @click="showEditBoard(board)">编辑</el-dropdown-item>
                <el-dropdown-item @click="handleDeleteBoard(board.id)" divided>删除</el-dropdown-item>
              </template>
            </el-dropdown>
          </div>

          <!-- 任务卡片列表（拖拽区） -->
          <draggable
            :list="getBoardTasks(board.id)"
            :group="{ name: 'tasks', pull: true, put: true }"
            item-key="id"
            class="column-tasks"
            ghost-class="drag-ghost"
            drag-class="drag-dragging"
            @change="(evt: any) => handleDragChange(evt, board.id)"
          >
            <template #item="{ element }">
              <div class="task-card" @click="openTaskDetail(element.id)">
                <div class="card-priority" :class="element.priority"></div>
                <div class="card-title">{{ element.title }}</div>
                <div class="card-meta">
                  <el-tag v-for="tag in (element.tags || [])" :key="tag" size="small" class="card-tag">{{ tag }}</el-tag>
                </div>
                <div class="card-footer">
                  <div class="card-assignee" v-if="element.assignee_id">
                    <el-avatar :size="20" icon="UserFilled" />
                  </div>
                  <div class="card-badges">
                    <span v-if="element.child_count > 0" class="badge">
                      <el-icon :size="12"><Grid /></el-icon> {{ element.child_count }}
                    </span>
                    <span v-if="element.due_date" class="badge" :class="{ overdue: isOverdue(element.due_date) }">
                      <el-icon :size="12"><Calendar /></el-icon> {{ formatDate(element.due_date, 'MM-DD') }}
                    </span>
                  </div>
                </div>
              </div>
            </template>
          </draggable>

          <!-- 添加任务按钮 -->
          <div class="column-footer">
            <el-button link size="small" @click="openNewTask(board.id)">
              <el-icon><Plus /></el-icon> 添加任务
            </el-button>
          </div>
        </div>

        <!-- 添加新列按钮 -->
        <div class="add-column-btn" v-if="boards.length < 8">
          <el-button @click="showAddBoard = true">
            <el-icon><Plus /></el-icon> 添加列
          </el-button>
        </div>
      </div>
    </div>

    <!-- 任务详情弹窗 -->
    <TaskDetailDialog
      v-model:visible="showTaskDetail"
      :task-id="selectedTaskId"
      :project-id="projectId"
      @updated="loadBoard"
    />

    <!-- 添加看板列弹窗 -->
    <el-dialog v-model="showAddBoard" title="添加看板列" width="400px">
      <el-form :model="boardForm" label-position="top">
        <el-form-item label="列名称" required>
          <el-input v-model="boardForm.name" placeholder="如「设计中」「测试中」" maxlength="20" />
        </el-form-item>
        <el-form-item label="颜色">
          <el-color-picker v-model="boardForm.color" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddBoard = false">取消</el-button>
        <el-button type="primary" @click="handleAddBoard" :loading="addingBoard">确定</el-button>
      </template>
    </el-dialog>

    <!-- 编辑看板列弹窗 -->
    <el-dialog v-model="showEditBoardDialog" title="编辑看板列" width="400px">
      <el-form :model="editBoardForm" label-position="top">
        <el-form-item label="列名称" required>
          <el-input v-model="editBoardForm.name" maxlength="20" />
        </el-form-item>
        <el-form-item label="颜色">
          <el-color-picker v-model="editBoardForm.color" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditBoardDialog = false">取消</el-button>
        <el-button type="primary" @click="handleUpdateBoard">确定</el-button>
      </template>
    </el-dialog>

    <!-- 新建任务弹窗 -->
    <el-dialog v-model="showNewTask" title="新建任务" width="480px">
      <el-form :model="newTaskForm" label-position="top">
        <el-form-item label="任务标题" required>
          <el-input v-model="newTaskForm.title" placeholder="输入任务标题" maxlength="200" size="large" />
        </el-form-item>
        <el-form-item label="描述">
          <div class="desc-input-wrap">
            <el-input v-model="newTaskForm.description" type="textarea" :rows="3" placeholder="任务描述（支持 Markdown）" />
            <el-button
              link
              size="small"
              class="ai-autocomplete-btn"
              :loading="aiCompleting"
              @click="handleAiAutocomplete"
              :disabled="!newTaskForm.title.trim()"
            >
              <el-icon><MagicStick /></el-icon> AI 补全
            </el-button>
          </div>
        </el-form-item>
        <el-form-item label="优先级">
          <el-radio-group v-model="newTaskForm.priority">
            <el-radio-button value="low">低</el-radio-button>
            <el-radio-button value="medium">中</el-radio-button>
            <el-radio-button value="high">高</el-radio-button>
            <el-radio-button value="urgent">紧急</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="截止日期">
          <el-date-picker v-model="newTaskForm.due_date" type="date" placeholder="选择日期" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showNewTask = false">取消</el-button>
        <el-button type="primary" @click="handleCreateTask" :loading="creatingTask">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue";
import { useRoute } from "vue-router";
import { ElMessage, ElMessageBox } from "element-plus";
import { Search, Grid, List, ArrowDown, Plus, MoreFilled, Calendar, MagicStick } from "@element-plus/icons-vue";
import draggable from "vuedraggable";
import {
  getProjectDetailApi, getBoardsApi, createBoardApi, updateBoardApi, deleteBoardApi,
  getMembersApi, type ProjectInfo, type BoardInfo, type MemberInfo,
} from "@/api/project";
import {
  getBoardTasksApi, createTaskApi, reorderTasksApi, updateTaskApi,
  type TaskSimpleInfo,
} from "@/api/task";
import { autocompleteApi } from "@/api/ai";
import { formatDate } from "@/utils";
import TaskDetailDialog from "./TaskDetailDialog.vue";

const route = useRoute();
const projectId = Number(route.params.projectId);

// 项目信息
const project = ref<ProjectInfo | null>(null);
const members = ref<MemberInfo[]>([]);
const boards = ref<BoardInfo[]>([]);
const allTasks = ref<Map<number, TaskSimpleInfo[]>>(new Map());
const loading = ref(false);
const viewMode = ref("board");

// 筛选
const filterKeyword = ref("");
const filterStatus = ref("");
const filterPriority = ref("");
const filterAssignee = ref<number | "">("");

// 看板列弹窗
const showAddBoard = ref(false);
const addingBoard = ref(false);
const boardForm = reactive({ name: "", color: "#0066cc" });
const showEditBoardDialog = ref(false);
const editingBoardId = ref(0);
const editBoardForm = reactive({ name: "", color: "" });

// 任务详情弹窗
const showTaskDetail = ref(false);
const selectedTaskId = ref(0);

// 新建任务
const showNewTask = ref(false);
const newTaskBoardId = ref(0);
const creatingTask = ref(false);
const aiCompleting = ref(false);
const newTaskForm = reactive({
  title: "", description: "", priority: "medium",
  due_date: null as Date | null,
});

async function loadProject() {
  try {
    const [projRes, boardRes, memberRes] = await Promise.all([
      getProjectDetailApi(projectId),
      getBoardsApi(projectId),
      getMembersApi(projectId),
    ]);
    project.value = projRes.data;
    boards.value = boardRes.data;
    members.value = memberRes.data;
    await loadAllTasks();
  } catch { /* 错误已在拦截器处理 */ }
}

async function loadAllTasks() {
  const results = await Promise.allSettled(
    boards.value.map((board) => getBoardTasksApi(board.id))
  );
  boards.value.forEach((board, i) => {
    const r = results[i];
    allTasks.value.set(board.id, r.status === "fulfilled" ? r.value.data : []);
  });
}

async function loadBoard() {
  await loadAllTasks();
}

function getBoardTasks(boardId: number): TaskSimpleInfo[] {
  return allTasks.value.get(boardId) || [];
}

function getBoardTaskCount(boardId: number): number {
  return (allTasks.value.get(boardId) || []).length;
}

function isOverdue(date: string): boolean {
  return new Date(date) < new Date();
}

// 拖拽处理：任务跨列移动时，更新 status 并调用排序接口
async function handleDragChange(evt: any, targetBoardId: number) {
  if (evt.added) {
    const taskId = evt.added.element.id;
    const oldBoardId = findTaskBoard(taskId);
    try {
      // 更新为所在列对应的状态（按列顺序映射）
      const statusMap = ["todo", "in_progress", "in_review", "done"];
      const colIndex = boards.value.findIndex((b) => b.id === targetBoardId);
      const newStatus = statusMap[colIndex] || "todo";
      await updateTaskApi(taskId, { board_id: targetBoardId, status: newStatus });
      // 同步数据
      if (oldBoardId !== targetBoardId) {
        const oldTasks = allTasks.value.get(oldBoardId) || [];
        allTasks.value.set(oldBoardId, oldTasks.filter((t) => t.id !== taskId));
        evt.added.element.board_id = targetBoardId;
        evt.added.element.status = newStatus;
      }
      // 排序
      const taskIds = getBoardTasks(targetBoardId).map((t) => t.id);
      await reorderTasksApi({ board_id: targetBoardId, task_ids: taskIds });
    } catch { await loadBoard(); }
  }
}

function findTaskBoard(taskId: number): number {
  for (const [boardId, tasks] of allTasks.value.entries()) {
    if (tasks.some((t) => t.id === taskId)) return boardId;
  }
  return 0;
}

// 看板列操作
async function handleAddBoard() {
  if (!boardForm.name.trim()) return;
  addingBoard.value = true;
  try {
    await createBoardApi(projectId, { name: boardForm.name, color: boardForm.color });
    ElMessage.success("看板列添加成功");
    showAddBoard.value = false;
    boardForm.name = "";
    await loadProject();
  } catch { } finally { addingBoard.value = false; }
}

function showEditBoard(board: BoardInfo) {
  editingBoardId.value = board.id;
  editBoardForm.name = board.name;
  editBoardForm.color = board.color;
  showEditBoardDialog.value = true;
}

async function handleUpdateBoard() {
  await updateBoardApi(projectId, editingBoardId.value, { name: editBoardForm.name, color: editBoardForm.color });
  ElMessage.success("看板列已更新");
  showEditBoardDialog.value = false;
  await loadProject();
}

async function handleDeleteBoard(boardId: number) {
  await ElMessageBox.confirm("删除看板列后，列内任务不会删除但会移出该列。确定删除？", "确认删除", { type: "warning" });
  await deleteBoardApi(projectId, boardId);
  ElMessage.success("看板列已删除");
  await loadProject();
}

// 任务操作
function openTaskDetail(taskId: number) {
  selectedTaskId.value = taskId;
  showTaskDetail.value = true;
}

function openNewTask(boardId: number) {
  newTaskBoardId.value = boardId;
  newTaskForm.title = "";
  newTaskForm.description = "";
  newTaskForm.priority = "medium";
  newTaskForm.due_date = null;
  showNewTask.value = true;
}

async function handleAiAutocomplete() {
  if (!newTaskForm.title.trim()) return;
  aiCompleting.value = true;
  try {
    const res = await autocompleteApi({ title: newTaskForm.title });
    if (res.data.description) {
      newTaskForm.description = res.data.description;
    }
  } catch {
    ElMessage.error("AI 补全失败");
  } finally {
    aiCompleting.value = false;
  }
}

async function handleCreateTask() {
  if (!newTaskForm.title.trim()) return;
  creatingTask.value = true;
  try {
    await createTaskApi(projectId, {
      board_id: newTaskBoardId.value,
      title: newTaskForm.title,
      description: newTaskForm.description,
      priority: newTaskForm.priority,
      due_date: newTaskForm.due_date?.toISOString(),
    });
    ElMessage.success("任务创建成功");
    showNewTask.value = false;
    await loadBoard();
  } catch { } finally { creatingTask.value = false; }
}

// 搜索
function handleSearch() {
  loadBoard();
}

onMounted(() => loadProject());
</script>

<style lang="scss" scoped>
.board-page {
  display: flex;
  flex-direction: column;
  height: 100%;
}

/* 项目头部 */
.project-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;

  h2 {
    font-size: 28px;
    font-weight: 600;
    color: #1d1d1f;
    letter-spacing: -0.28px;
  }

  .project-meta {
    display: flex;
    gap: 16px;
    font-size: 14px;
    color: #7a7a7a;
    margin-top: 4px;
  }

  .project-actions {
    display: flex;
    align-items: center;
    gap: 8px;

    .search-input { width: 200px; }
  }
}

/* 筛选栏 */
.filter-bar {
  display: flex;
  gap: 8px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}

/* 看板主体 */
.board-container {
  flex: 1;
  overflow-x: auto;
  overflow-y: hidden;
}

.board-wrapper {
  display: flex;
  gap: 16px;
  height: 100%;
  padding-bottom: 8px;
}

/* 看板列 */
.board-column {
  width: 280px;
  min-width: 280px;
  background: #f5f5f7;
  border-radius: 12px;
  border-top: 3px solid #0066cc;
  display: flex;
  flex-direction: column;
  max-height: 100%;
}

.column-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px 10px;

  .column-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 15px;
    font-weight: 600;
    color: #1d1d1f;

    .color-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
    }

    .task-count {
      font-size: 12px;
      color: #7a7a7a;
      background: #e0e0e0;
      padding: 1px 8px;
      border-radius: 9999px;
    }
  }
}

/* 任务卡片列表 */
.column-tasks {
  flex: 1;
  overflow-y: auto;
  padding: 0 12px;
  min-height: 60px;
}

.task-card {
  background: #ffffff;
  border-radius: 11px;
  padding: 14px;
  margin-bottom: 8px;
  border: 1px solid #e0e0e0;
  cursor: pointer;
  transition: all 0.15s ease;

  &:hover {
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
    transform: translateY(-1px);
  }

  .card-priority {
    width: 100%;
    height: 3px;
    border-radius: 2px;
    margin-bottom: 8px;

    &.urgent { background: #ff3b30; }
    &.high { background: #ff9500; }
    &.medium { background: #007aff; }
    &.low { background: #34c759; }
  }

  .card-title {
    font-size: 14px;
    font-weight: 500;
    color: #1d1d1f;
    line-height: 1.4;
    margin-bottom: 8px;
  }

  .card-meta {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
    margin-bottom: 8px;

    .card-tag { font-size: 11px; }
  }

  .card-footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 12px;

    .badge {
      display: inline-flex;
      align-items: center;
      gap: 2px;
      color: #7a7a7a;

      &.overdue { color: #ff3b30; }
    }
  }
}

.drag-ghost { opacity: 0.4; background: #e0e0e0; border-radius: 11px; }
.drag-dragging { opacity: 0.8; transform: rotate(2deg); box-shadow: 3px 5px 30px rgba(0, 0, 0, 0.22) !important; }

.column-footer {
  padding: 8px 16px;
  border-top: 1px solid #e0e0e0;
}

.add-column-btn {
  min-width: 120px;
  display: flex;
  align-items: flex-start;
  padding-top: 8px;
}

.desc-input-wrap {
  position: relative;
  width: 100%;
  .ai-autocomplete-btn {
    position: absolute;
    bottom: 8px;
    right: 8px;
    z-index: 1;
  }
}
</style>
