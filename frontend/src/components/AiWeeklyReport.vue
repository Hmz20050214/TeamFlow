<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    title="AI 智能周报"
    width="700px"
    :close-on-click-modal="false"
  >
    <div v-loading="generating">
      <!-- 参数输入 -->
      <el-form :model="form" label-position="top" v-if="!reportContent">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="项目名称" required>
              <el-input v-model="form.project_name" placeholder="项目名称" size="large" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="完成率">
              <el-input-number v-model="form.stats.completion_rate" :min="0" :max="100" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="AI Agent">
              <el-select v-model="form.ai_domain" style="width: 100%">
                <el-option
                  v-for="opt in aiDomainOptions"
                  :key="opt.key"
                  :label="opt.label"
                  :value="opt.key"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="已完成任务数">
              <el-input-number v-model="form.stats.done" :min="0" style="width:100%" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="进行中任务数">
              <el-input-number v-model="form.stats.in_progress" :min="0" style="width:100%" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="本周完成的关键任务">
          <div v-for="(t, idx) in form.tasks_done" :key="'done-'+idx" class="task-input-row">
            <el-input v-model="form.tasks_done[idx]" placeholder="任务描述" size="small" />
            <el-button link type="danger" @click="form.tasks_done.splice(idx, 1)"><el-icon><Close /></el-icon></el-button>
          </div>
          <el-button link size="small" @click="form.tasks_done.push('')"><el-icon><Plus /></el-icon> 添加</el-button>
        </el-form-item>
        <el-form-item label="下周计划">
          <div v-for="(t, idx) in form.tasks_planned" :key="'plan-'+idx" class="task-input-row">
            <el-input v-model="form.tasks_planned[idx]" placeholder="计划描述" size="small" />
            <el-button link type="danger" @click="form.tasks_planned.splice(idx, 1)"><el-icon><Close /></el-icon></el-button>
          </div>
          <el-button link size="small" @click="form.tasks_planned.push('')"><el-icon><Plus /></el-icon> 添加</el-button>
        </el-form-item>
      </el-form>

      <!-- 生成的周报 -->
      <div class="report-preview" v-if="reportContent">
        <div class="report-toolbar">
          <span class="report-label">
            AI 生成结果
            <el-tag size="small" type="info" style="margin-left: 8px">{{ currentDomainLabel }}</el-tag>
          </span>
          <el-button size="small" @click="handleCopy">复制</el-button>
        </div>
        <div class="report-content" v-html="renderMarkdown(reportContent)"></div>
      </div>
    </div>

    <template #footer>
      <el-button @click="handleClose">关闭</el-button>
      <el-button v-if="!reportContent" type="primary" @click="handleGenerate" :loading="generating" :disabled="!canGenerate">
        生成周报
      </el-button>
      <el-button v-if="reportContent" @click="handleRetry">重新生成</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch } from "vue";
import { ElMessage } from "element-plus";
import { Plus, Close } from "@element-plus/icons-vue";
import { weeklyReportApi } from "@/api/ai";
import { useAiStore } from "@/stores/modules/ai";
import type { DomainOption } from "@/types/ai";

const props = defineProps<{
  visible: boolean;
  projectName?: string;
  stats?: { done: number; in_progress: number; completion_rate: number };
}>();
const emit = defineEmits<{ "update:visible": [boolean] }>();

const generating = ref(false);
const reportContent = ref("");
const aiDomainOptions = ref<DomainOption[]>([]);

const aiStore = useAiStore();

const currentDomainLabel = computed(() => {
  const opt = aiDomainOptions.value.find((d) => d.key === form.ai_domain);
  return opt?.label || "通用模式";
});

const form = reactive({
  project_name: "",
  stats: { done: 0, in_progress: 0, completion_rate: 0 },
  tasks_done: [""],
  tasks_planned: [""],
  ai_domain: "general",
});

// 初始化：先用 store 默认值，不阻塞 UI；后台异步刷新
aiDomainOptions.value = aiStore.domainOptions;
form.ai_domain = aiStore.currentDomain;
aiStore.fetchDomains().then(() => {
  aiDomainOptions.value = aiStore.domainOptions;
});

// 从 props 预填
watch(
  () => props.visible,
  (v) => {
    if (v) {
      form.project_name = props.projectName || "";
      if (props.stats) {
        form.stats = { ...props.stats };
      }
      reportContent.value = "";
    }
  },
);

const canGenerate = computed(
  () => form.project_name.trim() && form.tasks_done.some((t) => t.trim())
);

function renderMarkdown(text: string): string {
  return text
    .replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>")
    .replace(/\*(.*?)\*/g, "<em>$1</em>")
    .replace(/^### (.*$)/gm, "<h4>$1</h4>")
    .replace(/^## (.*$)/gm, "<h3>$1</h3>")
    .replace(/^# (.*$)/gm, "<h2>$1</h2>")
    .replace(/^- (.*$)/gm, "<li>$1</li>")
    .replace(/\n/g, "<br>");
}

async function handleGenerate() {
  if (!canGenerate.value) return;
  generating.value = true;
  try {
    const res = await weeklyReportApi({
      project_name: form.project_name,
      stats: form.stats,
      tasks_done: form.tasks_done.filter((t) => t.trim()),
      tasks_planned: form.tasks_planned.filter((t) => t.trim()),
      ai_domain: form.ai_domain,
    });
    reportContent.value = res.data.content;
  } catch {
    ElMessage.error("AI 生成周报失败，请稍后重试");
  } finally {
    generating.value = false;
  }
}

function handleCopy() {
  navigator.clipboard.writeText(reportContent.value).then(() => {
    ElMessage.success("周报已复制到剪贴板");
  });
}

function handleRetry() {
  reportContent.value = "";
}

function handleClose() {
  emit("update:visible", false);
}
</script>

<style lang="scss" scoped>
.task-input-row {
  display: flex;
  gap: 8px;
  margin-bottom: 6px;
  align-items: center;
}

.report-preview {
  .report-toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;

    .report-label {
      font-size: 15px;
      font-weight: 600;
      color: #1d1d1f;
    }
  }

  .report-content {
    padding: 20px 24px;
    background: #f5f5f7;
    border-radius: 12px;
    font-size: 14px;
    line-height: 1.8;
    color: #1d1d1f;
    max-height: 450px;
    overflow-y: auto;

    :deep(h2) { font-size: 22px; margin: 16px 0 8px; }
    :deep(h3) { font-size: 18px; margin: 12px 0 6px; }
    :deep(h4) { font-size: 15px; margin: 8px 0 4px; }
    :deep(li) { margin-left: 20px; }
    :deep(strong) { font-weight: 600; }
  }
}
</style>
