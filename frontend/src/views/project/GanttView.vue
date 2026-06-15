<template>
  <div class="gantt-page">
    <div class="page-header">
      <h2>甘特图</h2>
      <div class="header-info">
        <span class="date-range">{{ startDate }} — {{ endDate }}</span>
      </div>
    </div>

    <div class="gantt-container" v-loading="loading">
      <!-- 左侧任务列表 -->
      <div class="gantt-left">
        <div class="gantt-header-row"><span>任务名称</span></div>
        <div v-for="task in tasks" :key="task.id" class="gantt-task-row" :class="{ child: task.parent_id }">
          <div class="task-name" :title="task.title">{{ task.parent_id ? '↳ ' : '' }}{{ task.title }}</div>
        </div>
      </div>

      <!-- 右侧时间轴 -->
      <div class="gantt-right" ref="ganttRightRef">
        <div class="gantt-timeline">
          <div class="gantt-header-row">
            <div v-for="day in dayColumns" :key="day.date" class="day-cell" :class="{ weekend: day.isWeekend }">
              {{ day.label }}
            </div>
          </div>
          <div v-for="task in tasks" :key="task.id" class="gantt-task-row" :class="{ child: task.parent_id }">
            <div class="bar-row">
              <div
                v-if="task.due_date"
                class="task-bar"
                :style="getBarStyle(task)"
                @mousedown="startDrag($event, task)"
                :title="`${task.title}: ${task.start_date || '未设置'} → ${task.due_date}`"
              >
                {{ task.title }}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="gantt-legend">
      <span><span class="dot" style="background:#0066cc"></span> 任务</span>
      <span><span class="dot" style="background:#ff9500"></span> 今日</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from "vue";
import { useRoute } from "vue-router";
import { filterTasksApi, updateTaskApi, type TaskSimpleInfo } from "@/api/task";
import dayjs from "dayjs";

const route = useRoute();
const projectId = Number(route.params.projectId);
const tasks = ref<any[]>([]);
const loading = ref(false);
const ganttRightRef = ref<HTMLElement>();

// 计算甘特图日期范围（当前月 ± 15天）
const today = dayjs();
const startDate = computed(() => today.subtract(15, "day").format("MM-DD"));
const endDate = computed(() => today.add(30, "day").format("MM-DD"));

// 生成日列
const dayColumns = computed(() => {
  const cols = [];
  for (let i = -15; i <= 30; i++) {
    const day = today.add(i, "day");
    cols.push({
      date: day.format("YYYY-MM-DD"),
      label: i === 0 ? "今天" : day.format("MM/DD"),
      isWeekend: day.day() === 0 || day.day() === 6,
    });
  }
  return cols;
});

function getBarStyle(task: any) {
  const dueDate = dayjs(task.due_date);
  const startDate = task.start_date ? dayjs(task.start_date) : dueDate.subtract(3, "day");
  const totalDays = 46; // -15 to +30
  const colWidth = 40; // px per column
  const barStart = Math.max(0, startDate.diff(today.subtract(15, "day"), "day"));
  const barDuration = Math.max(1, dueDate.diff(startDate, "day") + 1);

  // 根据优先级颜色
  const colors: any = { urgent: "#ff3b30", high: "#ff9500", medium: "#0066cc", low: "#34c759" };
  const bg = colors[task.priority] || "#0066cc";

  return {
    left: `${barStart * colWidth}px`,
    width: `${barDuration * colWidth}px`,
    backgroundColor: bg,
  };
}

function startDrag(evt: MouseEvent, task: any) {
  // 简单实现：拖拽调整任务时间会弹出日期选择器
  evt.preventDefault();
  // 完整的拖拽实现需要更复杂的时间轴交互
}

async function loadTasks() {
  loading.value = true;
  try {
    const res = await filterTasksApi(projectId, { page: 1, page_size: 100 });
    tasks.value = res.data.items.filter((t: any) => t.due_date || t.parent_id);
  } catch { } finally { loading.value = false; }
}

onMounted(loadTasks);
</script>

<style lang="scss" scoped>
.gantt-page { max-width: 100%; overflow-x: hidden; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;
  h2 { font-size: 28px; font-weight: 600; color: #1d1d1f; }
  .date-range { font-size: 14px; color: #7a7a7a; }
}
.gantt-container { display: flex; border: 1px solid #e0e0e0; border-radius: 12px; overflow: hidden; background: #fff; }
.gantt-left { width: 280px; flex-shrink: 0; border-right: 1px solid #e0e0e0; }
.gantt-right { flex: 1; overflow-x: auto; }
.gantt-header-row { display: flex; background: #f5f5f7; border-bottom: 1px solid #e0e0e0; height: 36px; align-items: center; padding: 0 12px;
  font-size: 13px; font-weight: 600; color: #1d1d1f;
}
.gantt-task-row { height: 40px; border-bottom: 1px solid #f0f0f0; display: flex; align-items: center; padding: 0 12px; font-size: 13px;
  &.child { padding-left: 24px; font-size: 12px; color: #7a7a7a; }
  .task-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
}
.day-cell { width: 40px; text-align: center; font-size: 11px; color: #7a7a7a; flex-shrink: 0;
  &.weekend { color: #cccccc; }
}
.bar-row { position: relative; height: 24px; width: 100%; }
.task-bar {
  position: absolute; top: 2px; height: 20px; border-radius: 4px; color: #fff; font-size: 11px;
  padding: 0 6px; line-height: 20px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  cursor: pointer; opacity: 0.9;
  &:hover { opacity: 1; }
}
.gantt-legend { display: flex; gap: 16px; margin-top: 12px; font-size: 12px; color: #7a7a7a;
  .dot { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 4px; }
}
</style>
