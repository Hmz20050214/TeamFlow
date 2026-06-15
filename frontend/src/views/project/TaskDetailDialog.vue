<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    :title="task?.title || '任务详情'"
    width="720px"
    :close-on-click-modal="false"
    @open="loadTask"
  >
    <div class="task-detail" v-if="task" v-loading="loading">
      <!-- 状态与优先级 -->
      <div class="detail-row">
        <el-select v-model="editForm.status" @change="handleSave" size="small">
          <el-option label="待办" value="todo" />
          <el-option label="进行中" value="in_progress" />
          <el-option label="审核中" value="in_review" />
          <el-option label="已完成" value="done" />
        </el-select>
        <el-select v-model="editForm.priority" @change="handleSave" size="small">
          <el-option label="低优先级" value="low" />
          <el-option label="中优先级" value="medium" />
          <el-option label="高优先级" value="high" />
          <el-option label="紧急" value="urgent" />
        </el-select>
        <el-select v-model="editForm.assignee_id" placeholder="负责人" @change="handleSave" size="small" clearable>
          <el-option v-for="m in members" :key="m.user_id" :label="m.username" :value="m.user_id" />
        </el-select>
      </div>

      <!-- 描述 -->
      <div class="detail-section">
        <div class="section-title">描述</div>
        <el-input v-model="editForm.description" type="textarea" :rows="4" placeholder="添加任务描述（支持 Markdown）" @blur="handleSave" />
      </div>

      <!-- 元信息 -->
      <div class="detail-row meta-row">
        <div class="meta-item">
          <span class="meta-label">截止日期</span>
          <el-date-picker v-model="editForm.due_date" type="date" size="small" @change="handleSave" placeholder="无" />
        </div>
        <div class="meta-item">
          <span class="meta-label">预估工时</span>
          <el-input-number v-model="editForm.estimated_hours" :min="0" :precision="1" size="small" @change="handleSave" />
        </div>
        <div class="meta-item">
          <span class="meta-label">实际工时</span>
          <el-input-number v-model="editForm.actual_hours" :min="0" :precision="1" size="small" @change="handleSave" />
        </div>
      </div>

      <!-- 标签 -->
      <div class="detail-section">
        <div class="section-title">标签</div>
        <el-tag v-for="(tag, idx) in (editForm.tags || [])" :key="idx" closable @close="removeTag(idx)" size="small" style="margin-right: 4px;">
          {{ tag }}
        </el-tag>
        <el-input v-if="showTagInput" ref="tagInputRef" v-model="tagInput" size="small" @blur="addTag" @keyup.enter="addTag" style="width: 80px;" />
        <el-button v-else size="small" @click="showTagInput = true">+ 添加标签</el-button>
      </div>

      <!-- 子任务 -->
      <div class="detail-section">
        <div class="section-title">
          子任务 ({{ task.children?.length || 0 }})
          <el-button link size="small" @click="showAddSubtask = !showAddSubtask">
            <el-icon><Plus /></el-icon> 添加
          </el-button>
          <el-button link size="small" type="warning" @click="handleAiBreakdown" :loading="aiBreakingDown" style="margin-left: 4px;">
            <el-icon><MagicStick /></el-icon> AI 拆解
          </el-button>
        </div>
        <div v-if="showAddSubtask" class="add-subtask-form">
          <el-input v-model="subtaskTitle" placeholder="子任务标题" size="small" @keyup.enter="handleAddSubtask" />
          <el-button size="small" type="primary" @click="handleAddSubtask" :loading="addingSubtask">添加</el-button>
        </div>
        <div v-for="child in task.children" :key="child.id" class="subtask-item">
          <el-checkbox :model-value="child.is_completed" @change="toggleSubtask(child.id, $event)" />
          <span :class="{ completed: child.is_completed }">{{ child.title }}</span>
        </div>
      </div>

      <!-- 操作时间线 -->
      <div class="detail-section">
        <div class="section-title">操作记录</div>
        <el-timeline>
          <el-timeline-item
            v-for="log in task.logs"
            :key="log.id"
            :timestamp="formatDate(log.create_time)"
            placement="top"
          >
            {{ log.comment || log.action }}
          </el-timeline-item>
        </el-timeline>
      </div>
    </div>

    <template #footer>
      <el-button @click="$emit('update:visible', false)">关闭</el-button>
      <el-button type="danger" plain @click="handleDelete">删除任务</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, watch, nextTick } from "vue";
import { ElMessage, ElMessageBox } from "element-plus";
import { Plus, MagicStick } from "@element-plus/icons-vue";
import {
  getTaskDetailApi, updateTaskApi, deleteTaskApi, createSubtaskApi,
  type TaskInfo,
} from "@/api/task";
import { getMembersApi, type MemberInfo } from "@/api/project";
import { breakdownTaskApi } from "@/api/ai";
import { useAiStore } from "@/stores/modules/ai";
import { formatDate } from "@/utils";

const props = defineProps<{ visible: boolean; taskId: number; projectId: number }>();
const emit = defineEmits<{ "update:visible": [boolean]; updated: [] }>();

const aiStore = useAiStore();

const task = ref<TaskInfo | null>(null);
const members = ref<MemberInfo[]>([]);
const loading = ref(false);
const showTagInput = ref(false);
const tagInput = ref("");
const tagInputRef = ref();

// 可编辑字段
const editForm = reactive({
  status: "", priority: "", description: "", assignee_id: undefined as number | undefined,
  due_date: null as Date | null, estimated_hours: 0, actual_hours: 0,
  tags: [] as string[],
});

// 子任务
const showAddSubtask = ref(false);
const subtaskTitle = ref("");
const addingSubtask = ref(false);
const aiBreakingDown = ref(false);

async function loadTask() {
  if (!props.taskId) return;
  loading.value = true;
  try {
    const [taskRes, memberRes] = await Promise.all([
      getTaskDetailApi(props.taskId),
      getMembersApi(props.projectId),
    ]);
    task.value = taskRes.data;
    members.value = memberRes.data;
    // 同步到编辑表单
    editForm.status = task.value.status;
    editForm.priority = task.value.priority;
    editForm.description = task.value.description || "";
    editForm.assignee_id = task.value.assignee_id;
    editForm.due_date = task.value.due_date ? new Date(task.value.due_date) : null;
    editForm.estimated_hours = task.value.estimated_hours || 0;
    editForm.actual_hours = task.value.actual_hours || 0;
    editForm.tags = [...(task.value.tags || [])];
  } catch { } finally { loading.value = false; }
}

async function handleSave() {
  if (!task.value) return;
  try {
    await updateTaskApi(task.value.id, {
      status: editForm.status, priority: editForm.priority,
      description: editForm.description, assignee_id: editForm.assignee_id,
      due_date: editForm.due_date?.toISOString(),
      estimated_hours: editForm.estimated_hours, actual_hours: editForm.actual_hours,
      tags: editForm.tags,
    });
    emit("updated");
  } catch { }
}

// 标签操作
function addTag() {
  if (tagInput.value.trim()) {
    editForm.tags.push(tagInput.value.trim());
    tagInput.value = "";
    showTagInput.value = false;
    handleSave();
  }
}

function removeTag(idx: number) {
  editForm.tags.splice(idx, 1);
  handleSave();
}

// 子任务操作
async function handleAddSubtask() {
  if (!subtaskTitle.value.trim()) return;
  addingSubtask.value = true;
  try {
    await createSubtaskApi(props.taskId, { title: subtaskTitle.value });
    ElMessage.success("子任务已添加");
    subtaskTitle.value = "";
    showAddSubtask.value = false;
    await loadTask();
    emit("updated");
  } catch { } finally { addingSubtask.value = false; }
}

async function handleAiBreakdown() {
  if (!task.value) return;
  aiBreakingDown.value = true;
  try {
    const res = await breakdownTaskApi({
      task_title: task.value.title,
      task_desc: task.value.description || "",
      mode: "steps",
      ai_domain: aiStore.currentDomain,
    });
    const subtasks = res.data.subtasks;
    if (subtasks?.length) {
      // 批量创建子任务
      for (const st of subtasks) {
        await createSubtaskApi(props.taskId, { title: st.title });
      }
      ElMessage.success(`AI 已拆解 ${subtasks.length} 个子任务`);
      await loadTask();
      emit("updated");
    } else {
      ElMessage.warning("AI 未能拆解出子任务，请手动添加");
    }
  } catch {
    ElMessage.error("AI 拆解失败，请稍后重试");
  } finally {
    aiBreakingDown.value = false;
  }
}

async function toggleSubtask(childId: number, checked: any) {
  await updateTaskApi(childId, { is_completed: checked });
}

async function handleDelete() {
  await ElMessageBox.confirm("确定删除该任务及其所有子任务吗？此操作不可撤销。", "确认删除", { type: "warning" });
  await deleteTaskApi(props.taskId);
  ElMessage.success("任务已删除");
  emit("updated");
  emit("update:visible", false);
}
</script>

<style lang="scss" scoped>
.task-detail {
  .detail-row {
    display: flex;
    gap: 12px;
    margin-bottom: 16px;
    flex-wrap: wrap;
  }

  .detail-section {
    margin-bottom: 20px;

    .section-title {
      font-size: 15px;
      font-weight: 600;
      color: #1d1d1f;
      margin-bottom: 8px;
      display: flex;
      align-items: center;
      gap: 8px;
    }
  }

  .meta-row {
    .meta-item {
      display: flex;
      flex-direction: column;
      gap: 4px;

      .meta-label {
        font-size: 12px;
        color: #7a7a7a;
      }
    }
  }
}

.subtask-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 0;
  font-size: 14px;

  .completed {
    text-decoration: line-through;
    color: #7a7a7a;
  }
}

.add-subtask-form {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}
</style>
