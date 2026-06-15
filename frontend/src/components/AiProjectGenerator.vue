<template>
  <el-dialog
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    title="AI 智能生成项目"
    width="600px"
    :close-on-click-modal="false"
  >
    <!-- 输入表单 -->
    <el-form :model="form" label-position="top" v-if="!result">
      <el-form-item label="项目名称" required>
        <el-input v-model="form.name" placeholder="例如：电商平台重构" maxlength="100" size="large" />
      </el-form-item>
      <el-form-item label="项目目标" required>
        <el-input
          v-model="form.goal"
          type="textarea"
          :rows="3"
          placeholder="描述项目的核心目标，越详细 AI 拆解越精准"
          maxlength="500"
        />
      </el-form-item>
      <el-row :gutter="16">
        <el-col :span="8">
          <el-form-item label="预计周期">
            <el-select v-model="form.period" style="width: 100%">
              <el-option label="1 周" value="1周" />
              <el-option label="2 周" value="2周" />
              <el-option label="1 个月" value="1个月" />
              <el-option label="3 个月" value="3个月" />
              <el-option label="6 个月" value="6个月" />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="所属领域">
            <el-input v-model="form.domain" placeholder="Web 应用 / 小程序..." maxlength="50" />
          </el-form-item>
        </el-col>
        <el-col :span="8">
          <el-form-item label="AI Agent">
            <el-select v-model="form.ai_domain" style="width: 100%" @change="onDomainChange">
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
      <!-- 当前领域提示 -->
      <el-alert
        v-if="form.ai_domain !== 'general'"
        :title="domainHintText"
        type="info"
        :closable="false"
        show-icon
        style="margin-top: 4px"
      />
    </el-form>

    <!-- 生成结果 -->
    <div class="ai-result" v-if="result" v-loading="generating">
      <div class="result-suggestion" v-if="result.suggestion">
        <el-icon><InfoFilled /></el-icon>
        <span>{{ result.suggestion }}</span>
      </div>

      <el-collapse v-if="result.phases?.length" v-model="activePhases">
        <el-collapse-item
          v-for="(phase, pIdx) in result.phases"
          :key="pIdx"
          :title="phase.phase_name"
          :name="String(pIdx)"
        >
          <p class="phase-desc" v-if="phase.description">{{ phase.description }}</p>
          <el-checkbox-group v-model="selectedTasks" v-if="phase.tasks?.length">
            <div v-for="task in phase.tasks" :key="task" class="task-check-item">
              <el-checkbox :label="task" :value="task" />
            </div>
          </el-checkbox-group>
        </el-collapse-item>
      </el-collapse>

      <el-empty v-if="!result.phases?.length && !generating" description="AI 未能生成有效方案，请调整输入重试" :image-size="48" />
    </div>

    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button v-if="!result" type="primary" @click="handleGenerate" :loading="generating" :disabled="!canGenerate">
        智能生成
      </el-button>
      <template v-if="result">
        <el-button @click="handleRetry">重新生成</el-button>
        <el-button type="primary" @click="handleApply" :disabled="selectedTasks.length === 0">
          应用选中任务 ({{ selectedTasks.length }})
        </el-button>
      </template>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive, computed } from "vue";
import { ElMessage } from "element-plus";
import { InfoFilled } from "@element-plus/icons-vue";
import { generateProjectApi, type GenerateProjectResult } from "@/api/ai";
import { useAiStore } from "@/stores/modules/ai";
import type { DomainOption } from "@/types/ai";

const props = defineProps<{ visible: boolean }>();
const emit = defineEmits<{
  "update:visible": [boolean];
  "apply": [tasks: string[]];
}>();

const aiStore = useAiStore();

const form = reactive({
  name: "",
  goal: "",
  period: "1个月",
  domain: "Web 应用",
  ai_domain: "general",
});
const result = ref<GenerateProjectResult | null>(null);
const generating = ref(false);
const activePhases = ref<string[]>([]);
const selectedTasks = ref<string[]>([]);
const aiDomainOptions = ref<DomainOption[]>([]);

const canGenerate = computed(() => form.name.trim() && form.goal.trim());

const domainHintText = computed(() => {
  const map: Record<string, string> = {
    software_dev: "软件研发 Agent：将按标准研发流程拆解，包含技术栈标注与验收标准",
    course_homework: "课程设计 Agent：将按课程设计六个阶段拆解，包含交付物清单与得分要点",
  };
  return map[form.ai_domain] || "";
});

// 初始化：先用 store 默认值，不阻塞 UI；后台异步刷新
aiDomainOptions.value = aiStore.domainOptions;
form.ai_domain = aiStore.currentDomain;
aiStore.fetchDomains().then(() => {
  aiDomainOptions.value = aiStore.domainOptions;
});

function onDomainChange(domain: string) {
  aiStore.setDomain(domain);
}

async function handleGenerate() {
  if (!canGenerate.value) return;
  generating.value = true;
  result.value = null;
  try {
    const res = await generateProjectApi({
      name: form.name,
      goal: form.goal,
      period: form.period,
      domain: form.domain,
      ai_domain: form.ai_domain,
    });
    result.value = res.data;
    if (result.value.phases) {
      activePhases.value = result.value.phases.map((_, i) => String(i));
      selectedTasks.value = result.value.phases.flatMap((p) => p.tasks || []);
    }
    if (result.value.error) {
      ElMessage.warning("AI 返回数据异常，请重试");
    }
  } catch {
    ElMessage.error("AI 生成失败，请稍后重试");
  } finally {
    generating.value = false;
  }
}

function handleApply() {
  emit("apply", selectedTasks.value);
  handleClose();
}

function handleRetry() {
  result.value = null;
  selectedTasks.value = [];
}

function handleClose() {
  emit("update:visible", false);
  result.value = null;
  selectedTasks.value = [];
  form.name = "";
  form.goal = "";
}
</script>

<style lang="scss" scoped>
.ai-result {
  .result-suggestion {
    display: flex;
    align-items: flex-start;
    gap: 8px;
    padding: 12px 16px;
    background: #f0f7ff;
    border-radius: 12px;
    margin-bottom: 16px;
    font-size: 14px;
    color: #0066cc;
    line-height: 1.5;
  }

  :deep(.el-collapse-item__header) {
    font-size: 15px;
    font-weight: 600;
    padding: 10px 0;
  }
}

.phase-desc {
  font-size: 13px;
  color: #7a7a7a;
  margin: 0 0 8px 0;
}

.task-check-item {
  padding: 4px 0;

  :deep(.el-checkbox__label) {
    font-size: 14px;
    color: #1d1d1f;
  }
}
</style>
