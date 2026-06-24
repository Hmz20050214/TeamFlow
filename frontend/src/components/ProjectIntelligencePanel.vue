<template>
  <section class="intelligence-panel">
    <div class="section-head">
      <div>
        <h3>智能项目洞察</h3>
        <p>风险预警、健康度评分与智能任务分配基于当前项目真实数据计算</p>
      </div>
      <el-button size="small" :loading="loading" @click="loadInsights">刷新</el-button>
    </div>

    <el-skeleton v-if="loading && !health" :rows="5" animated />

    <template v-else>
      <el-row :gutter="16" class="insight-row">
        <el-col :xs="24" :md="8">
          <div class="insight-card health-card">
            <div class="card-title">项目健康度</div>
            <div class="health-main">
              <el-progress
                type="dashboard"
                :percentage="Math.round(health?.score || 0)"
                :color="scoreColor"
                :width="126"
              />
              <div class="health-summary">
                <el-tag :type="healthLevelType" effect="dark">{{ healthLevelText }}</el-tag>
                <p>{{ health?.summary || "暂无项目健康数据" }}</p>
              </div>
            </div>
            <div class="component-grid">
              <div v-for="item in componentItems" :key="item.key" class="component-item">
                <span>{{ item.label }}</span>
                <strong>{{ item.value }}</strong>
              </div>
            </div>
          </div>
        </el-col>

        <el-col :xs="24" :md="16">
          <div class="insight-card">
            <div class="card-title">AI 风险预警</div>
            <div class="risk-list">
              <div v-for="alert in alerts" :key="alert.title" class="risk-item" :class="`risk-${alert.level}`">
                <div class="risk-main">
                  <el-tag :type="riskType(alert.level)" size="small">{{ riskLevelText(alert.level) }}</el-tag>
                  <div>
                    <strong>{{ alert.title }}</strong>
                    <p>{{ alert.message }}</p>
                  </div>
                </div>
                <span class="risk-count">{{ alert.count }}</span>
              </div>
            </div>
          </div>
        </el-col>
      </el-row>

      <el-row :gutter="16" class="insight-row">
        <el-col :xs="24" :lg="14">
          <div class="insight-card">
            <div class="card-title">智能任务分配建议</div>
            <el-empty v-if="assignmentSuggestions.length === 0" description="暂无未完成任务" />
            <div v-else class="assignment-list">
              <div v-for="suggestion in assignmentSuggestions" :key="suggestion.task_id" class="assignment-item">
                <div class="task-line">
                  <div>
                    <strong>{{ suggestion.title }}</strong>
                    <div class="task-meta">
                      <el-tag size="small" :type="priorityType(suggestion.priority)">
                        {{ priorityText(suggestion.priority) }}
                      </el-tag>
                      <span v-if="suggestion.due_date">截止 {{ formatDate(suggestion.due_date) }}</span>
                    </div>
                  </div>
                  <span class="task-id">#{{ suggestion.task_id }}</span>
                </div>

                <div class="candidate-list">
                  <div v-for="candidate in suggestion.candidates" :key="candidate.user_id" class="candidate-item">
                    <div class="candidate-score">{{ candidate.score }}</div>
                    <div class="candidate-body">
                      <div class="candidate-name">
                        <strong>{{ candidate.username }}</strong>
                        <span>{{ candidate.open_tasks }} 个未完成 / {{ candidate.estimated_hours }}h</span>
                      </div>
                      <div class="tag-row">
                        <el-tag v-for="tag in candidate.matched_skills" :key="tag" size="small" effect="plain">
                          {{ tag }}
                        </el-tag>
                        <span v-if="candidate.matched_skills.length === 0" class="muted">按负载均衡推荐</span>
                      </div>
                      <p>{{ candidate.reasons[0] }}</p>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </el-col>

        <el-col :xs="24" :lg="10">
          <div class="insight-card">
            <div class="card-title">成员能力画像</div>
            <el-empty v-if="memberProfiles.length === 0" description="暂无项目成员" />
            <div v-else class="member-list">
              <div v-for="member in memberProfiles" :key="member.user_id" class="member-item">
                <div class="member-top">
                  <div>
                    <strong>{{ member.username }}</strong>
                    <span>{{ roleText(member.role) }}</span>
                  </div>
                  <el-tag :type="member.load_level === 'high' ? 'warning' : 'success'" size="small">
                    {{ member.load_level === "high" ? "负载偏高" : "负载正常" }}
                  </el-tag>
                </div>
                <div class="member-metrics">
                  <span>未完成 {{ member.open_tasks || 0 }}</span>
                  <span>已完成 {{ member.done_tasks || 0 }}</span>
                  <span>逾期 {{ member.overdue_tasks || 0 }}</span>
                </div>
                <div class="tag-row">
                  <el-tag v-for="tag in member.skill_tags" :key="tag" size="small" effect="plain">{{ tag }}</el-tag>
                  <span v-if="!member.skill_tags?.length" class="muted">未维护技能标签</span>
                </div>
              </div>
            </div>
          </div>
        </el-col>
      </el-row>
    </template>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { ElMessage } from "element-plus";
import {
  getProjectHealthApi,
  getRiskAlertsApi,
  getSmartAssignmentApi,
  type AssignmentSuggestion,
  type MemberProfile,
  type ProjectHealth,
  type RiskAlert,
} from "@/api/stats";

const props = defineProps<{
  projectId: number;
}>();

const loading = ref(false);
const health = ref<ProjectHealth | null>(null);
const alerts = ref<RiskAlert[]>([]);
const assignmentSuggestions = ref<AssignmentSuggestion[]>([]);
const memberProfiles = ref<MemberProfile[]>([]);

const componentItems = computed(() => {
  const components = health.value?.components;
  return [
    { key: "progress", label: "进度", value: `${Math.round(components?.progress || 0)}` },
    { key: "schedule", label: "排期", value: `${Math.round(components?.schedule || 0)}` },
    { key: "workload", label: "负载", value: `${Math.round(components?.workload || 0)}` },
    { key: "collaboration", label: "协作", value: `${Math.round(components?.collaboration || 0)}` },
  ];
});

const scoreColor = computed(() => {
  const score = health.value?.score || 0;
  if (score >= 85) return "#34c759";
  if (score >= 70) return "#007aff";
  if (score >= 50) return "#ff9500";
  return "#ff3b30";
});

const healthLevelType = computed(() => {
  const level = health.value?.level;
  if (level === "excellent" || level === "good") return "success";
  if (level === "warning") return "warning";
  if (level === "danger") return "danger";
  return "info";
});

const healthLevelText = computed(() => {
  const map: Record<string, string> = {
    excellent: "优秀",
    good: "良好",
    warning: "预警",
    danger: "高风险",
  };
  return map[health.value?.level || ""] || "暂无";
});

async function loadInsights() {
  if (!props.projectId) return;
  loading.value = true;
  try {
    const [healthRes, riskRes, assignmentRes] = await Promise.all([
      getProjectHealthApi(props.projectId),
      getRiskAlertsApi(props.projectId),
      getSmartAssignmentApi(props.projectId),
    ]);
    health.value = healthRes.data;
    alerts.value = riskRes.data.alerts;
    assignmentSuggestions.value = assignmentRes.data.suggestions;
    memberProfiles.value = healthRes.data.member_profiles;
  } catch (err: any) {
    ElMessage.error(err?.message || "智能洞察加载失败");
  } finally {
    loading.value = false;
  }
}

function riskType(level: RiskAlert["level"]) {
  const map: Record<RiskAlert["level"], "success" | "info" | "warning" | "danger"> = {
    success: "success",
    low: "info",
    medium: "warning",
    high: "danger",
  };
  return map[level];
}

function riskLevelText(level: RiskAlert["level"]) {
  const map: Record<RiskAlert["level"], string> = {
    success: "正常",
    low: "关注",
    medium: "中风险",
    high: "高风险",
  };
  return map[level];
}

function priorityType(priority: string) {
  const map: Record<string, "danger" | "warning" | "info" | "success"> = {
    urgent: "danger",
    high: "warning",
    medium: "info",
    low: "success",
  };
  return map[priority] || "info";
}

function priorityText(priority: string) {
  const map: Record<string, string> = {
    urgent: "紧急",
    high: "高",
    medium: "中",
    low: "低",
  };
  return map[priority] || priority;
}

function roleText(role?: string) {
  const map: Record<string, string> = {
    admin: "管理员",
    member: "成员",
    guest: "访客",
  };
  return role ? map[role] || role : "成员";
}

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return `${date.getMonth() + 1}/${date.getDate()}`;
}

onMounted(loadInsights);
watch(() => props.projectId, loadInsights);
</script>

<style lang="scss" scoped>
.intelligence-panel {
  margin-bottom: 20px;
}

.section-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
  margin-bottom: 12px;

  h3 {
    margin: 0;
    font-size: 20px;
    font-weight: 700;
    color: #1d1d1f;
  }

  p {
    margin: 4px 0 0;
    color: #6e6e73;
    font-size: 13px;
  }
}

.insight-row {
  margin-bottom: 16px;
}

.insight-card {
  height: 100%;
  background: #fff;
  border: 1px solid #e5e5ea;
  border-radius: 18px;
  padding: 18px;
}

.card-title {
  font-size: 15px;
  font-weight: 700;
  color: #1d1d1f;
  margin-bottom: 14px;
}

.health-main {
  display: flex;
  align-items: center;
  gap: 16px;
}

.health-summary {
  min-width: 0;

  p {
    margin: 10px 0 0;
    color: #3a3a3c;
    line-height: 1.5;
    font-size: 14px;
  }
}

.component-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-top: 14px;
}

.component-item {
  background: #f5f5f7;
  border-radius: 10px;
  padding: 9px 8px;
  text-align: center;

  span {
    display: block;
    color: #6e6e73;
    font-size: 12px;
  }

  strong {
    display: block;
    margin-top: 3px;
    color: #1d1d1f;
    font-size: 16px;
  }
}

.risk-list,
.assignment-list,
.member-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.risk-item {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding: 12px;
  border-radius: 12px;
  background: #f5f5f7;
  border-left: 4px solid #8e8e93;
}

.risk-high { border-left-color: #ff3b30; }
.risk-medium { border-left-color: #ff9500; }
.risk-low { border-left-color: #007aff; }
.risk-success { border-left-color: #34c759; }

.risk-main {
  display: flex;
  gap: 10px;
  align-items: flex-start;

  strong {
    display: block;
    color: #1d1d1f;
    font-size: 14px;
  }

  p {
    margin: 4px 0 0;
    color: #6e6e73;
    font-size: 13px;
    line-height: 1.4;
  }
}

.risk-count {
  color: #6e6e73;
  font-weight: 700;
}

.assignment-item,
.member-item {
  padding: 12px;
  border-radius: 12px;
  background: #f5f5f7;
}

.task-line,
.member-top,
.candidate-name {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.task-line strong,
.member-top strong,
.candidate-name strong {
  color: #1d1d1f;
}

.task-meta,
.member-metrics {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 7px;
  color: #6e6e73;
  font-size: 12px;
}

.task-id {
  color: #8e8e93;
  font-size: 12px;
}

.candidate-list {
  display: grid;
  gap: 8px;
  margin-top: 10px;
}

.candidate-item {
  display: grid;
  grid-template-columns: 42px 1fr;
  gap: 10px;
  background: #fff;
  border: 1px solid #e5e5ea;
  border-radius: 10px;
  padding: 10px;
}

.candidate-score {
  width: 42px;
  height: 42px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: #eef4ff;
  color: #0066cc;
  font-weight: 800;
}

.candidate-name span,
.member-top span {
  color: #6e6e73;
  font-size: 12px;
}

.candidate-body p {
  margin: 7px 0 0;
  color: #6e6e73;
  font-size: 12px;
}

.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 8px;
}

.muted {
  color: #8e8e93;
  font-size: 12px;
}

@media (max-width: 768px) {
  .section-head,
  .health-main,
  .task-line,
  .member-top,
  .candidate-name {
    align-items: flex-start;
    flex-direction: column;
  }

  .component-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
</style>
