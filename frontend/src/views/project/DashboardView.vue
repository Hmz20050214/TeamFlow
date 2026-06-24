<template>
  <div class="dashboard-page">
    <div class="page-header">
      <h2>数据驾驶舱</h2>
      <div class="page-header-actions">
        <el-button type="warning" plain size="small" @click="showAiReport = true">
          <el-icon><MagicStick /></el-icon> AI 生成周报
        </el-button>
        <el-select v-model="chartDays" @change="loadAll" size="small" style="width: 120px;">
          <el-option :value="7" label="近7天" />
          <el-option :value="14" label="近14天" />
          <el-option :value="30" label="近30天" />
        </el-select>
      </div>
    </div>

    <!-- 概览卡片 -->
    <el-row :gutter="20" class="overview-row">
      <el-col :span="6"><div class="stat-card"><div class="stat-value">{{ overview.total_tasks }}</div><div class="stat-label">总任务</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-value" style="color:#0066cc">{{ overview.completion_rate }}%</div><div class="stat-label">完成率</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-value overdue">{{ overview.overdue }}</div><div class="stat-label">逾期</div></div></el-col>
      <el-col :span="6"><div class="stat-card"><div class="stat-value">{{ overview.status_distribution?.in_progress || 0 }}</div><div class="stat-label">进行中</div></div></el-col>
    </el-row>

    <ProjectIntelligencePanel :project-id="projectId" />

    <!-- 图表区 -->
    <el-row :gutter="20">
      <!-- 任务状态饼图 -->
      <el-col :span="12">
        <div class="chart-panel"><div class="panel-title">任务状态分布</div>
          <div ref="pieChartRef" class="chart-box"></div>
        </div>
      </el-col>
      <!-- 完成趋势 -->
      <el-col :span="12">
        <div class="chart-panel"><div class="panel-title">任务完成趋势</div>
          <div ref="trendChartRef" class="chart-box"></div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <!-- 燃尽图 -->
      <el-col :span="16">
        <div class="chart-panel"><div class="panel-title">敏捷燃尽图</div>
          <div ref="burndownChartRef" class="chart-box"></div>
        </div>
      </el-col>
      <!-- 成员工作量 -->
      <el-col :span="8">
        <div class="chart-panel"><div class="panel-title">成员工作量</div>
          <div ref="workloadChartRef" class="chart-box"></div>
        </div>
      </el-col>
    </el-row>

    <!-- AI 周报 -->
    <AiWeeklyReport
      v-model:visible="showAiReport"
      :project-name="projectName"
      :stats="{ done: overview.status_distribution?.done || 0, in_progress: overview.status_distribution?.in_progress || 0, completion_rate: overview.completion_rate || 0 }"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch, nextTick } from "vue";
import { useRoute } from "vue-router";
import * as echarts from "echarts";
import { MagicStick } from "@element-plus/icons-vue";
import { getProjectOverviewApi, getTaskTrendApi, getMemberWorkloadApi, getBurndownApi } from "@/api/stats";
import { getProjectDetailApi } from "@/api/project";
import AiWeeklyReport from "@/components/AiWeeklyReport.vue";
import ProjectIntelligencePanel from "@/components/ProjectIntelligencePanel.vue";

const route = useRoute();
const projectId = Number(route.params.projectId);
const chartDays = ref(14);
const showAiReport = ref(false);
const projectName = ref("");

const pieChartRef = ref<HTMLElement>();
const trendChartRef = ref<HTMLElement>();
const burndownChartRef = ref<HTMLElement>();
const workloadChartRef = ref<HTMLElement>();

const overview = ref<any>({ total_tasks: 0, completion_rate: 0, overdue: 0, status_distribution: {} });

async function loadAll() {
  if (!projectId) return;
  const [ov, trend, workload, burndown, proj] = await Promise.all([
    getProjectOverviewApi(projectId),
    getTaskTrendApi(projectId, chartDays.value),
    getMemberWorkloadApi(projectId),
    getBurndownApi(projectId, chartDays.value),
    getProjectDetailApi(projectId),
  ]);
  overview.value = ov.data;
  projectName.value = proj.data.name;
  await nextTick();
  renderPieChart(ov.data.status_distribution);
  renderTrendChart(trend.data.trend);
  renderWorkloadChart(workload.data.workload);
  renderBurndownChart(burndown.data.burndown);
}

function renderPieChart(data: Record<string, number>) {
  if (!pieChartRef.value) return;
  const chart = echarts.init(pieChartRef.value);
  const labels: any = { todo: "待办", in_progress: "进行中", in_review: "审核中", done: "已完成" };
  const colors: any = { todo: "#8e8e93", in_progress: "#007aff", in_review: "#ff9500", done: "#34c759" };
  chart.setOption({
    tooltip: { trigger: "item" },
    series: [{
      type: "pie", radius: ["45%", "75%"], center: ["50%", "50%"],
      data: Object.entries(data).map(([k, v]) => ({ name: labels[k] || k, value: v, itemStyle: { color: colors[k] } })),
      label: { show: true, formatter: "{b}\n{d}%" },
      emphasis: { itemStyle: { shadowBlur: 10, shadowColor: "rgba(0,0,0,0.3)" } },
    }],
  });
}

function renderTrendChart(data: { date: string; completed: number }[]) {
  if (!trendChartRef.value) return;
  const chart = echarts.init(trendChartRef.value);
  chart.setOption({
    tooltip: { trigger: "axis" },
    xAxis: { type: "category", data: data.map((d) => d.date) },
    yAxis: { type: "value", minInterval: 1 },
    series: [{
      name: "已完成", type: "line", smooth: true,
      data: data.map((d) => d.completed),
      lineStyle: { color: "#34c759", width: 3 },
      areaStyle: { color: "rgba(52,199,89,0.1)" },
      itemStyle: { color: "#34c759" },
    }],
    grid: { left: 40, right: 20, top: 20, bottom: 30 },
  });
}

function renderBurndownChart(data: { date: string; remaining: number; ideal: number }[]) {
  if (!burndownChartRef.value) return;
  const chart = echarts.init(burndownChartRef.value);
  chart.setOption({
    tooltip: { trigger: "axis" },
    xAxis: { type: "category", data: data.map((d) => d.date) },
    yAxis: { type: "value", minInterval: 1 },
    series: [
      { name: "剩余任务", type: "line", data: data.map((d) => d.remaining), lineStyle: { color: "#007aff", width: 2 }, itemStyle: { color: "#007aff" } },
      { name: "理想线", type: "line", data: data.map((d) => d.ideal), lineStyle: { color: "#8e8e93", type: "dashed", width: 1 }, itemStyle: { color: "#8e8e93" } },
    ],
    grid: { left: 40, right: 20, top: 20, bottom: 30 },
  });
}

function renderWorkloadChart(data: { username: string; task_count: number }[]) {
  if (!workloadChartRef.value) return;
  const chart = echarts.init(workloadChartRef.value);
  chart.setOption({
    tooltip: { trigger: "axis" },
    xAxis: { type: "value", minInterval: 1 },
    yAxis: { type: "category", data: data.map((d) => d.username) },
    series: [{
      type: "bar",
      data: data.map((d) => d.task_count),
      itemStyle: { color: "#0066cc", borderRadius: [0, 4, 4, 0] },
      barMaxWidth: 24,
    }],
    grid: { left: 70, right: 20, top: 10, bottom: 20 },
  });
}

onMounted(loadAll);
</script>

<style lang="scss" scoped>
.dashboard-page { max-width: 1300px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;
  h2 { font-size: 28px; font-weight: 600; color: #1d1d1f; }
  .page-header-actions { display: flex; gap: 10px; align-items: center; }
}
.overview-row { margin-bottom: 20px; }
.stat-card { background: #fff; border-radius: 18px; padding: 24px; border: 1px solid #e0e0e0;
  .stat-value { font-size: 34px; font-weight: 600; color: #1d1d1f; &.overdue { color: #ff3b30; } }
  .stat-label { font-size: 14px; color: #7a7a7a; margin-top: 4px; }
}
.chart-panel { background: #fff; border-radius: 18px; border: 1px solid #e0e0e0; padding: 20px;
  .panel-title { font-size: 15px; font-weight: 600; color: #1d1d1f; margin-bottom: 12px; }
  .chart-box { height: 280px; }
}
</style>
