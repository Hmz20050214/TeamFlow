<template>
  <div class="calendar-page">
    <div class="page-header">
      <h2>日历视图</h2>
      <div class="month-nav">
        <el-button @click="prevMonth" :icon="ArrowLeft" circle size="small" />
        <span class="month-label">{{ currentMonth.format("YYYY 年 M 月") }}</span>
        <el-button @click="nextMonth" :icon="ArrowRight" circle size="small" />
      </div>
    </div>

    <!-- 星期头 -->
    <div class="calendar-grid">
      <div v-for="day in weekDays" :key="day" class="week-header">{{ day }}</div>

      <!-- 日期格 -->
      <div
        v-for="cell in calendarCells"
        :key="cell.date"
        class="day-cell"
        :class="{ today: cell.isToday, otherMonth: !cell.isCurrentMonth }"
      >
        <div class="day-number">{{ cell.dayNumber }}</div>
        <div class="day-tasks">
          <div
            v-for="task in cell.tasks"
            :key="task.id"
            class="task-chip"
            :class="task.priority"
            @click="$router.push(`/project/${projectId}/board`)"
          >
            {{ task.title }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from "vue";
import { useRoute } from "vue-router";
import { ArrowLeft, ArrowRight } from "@element-plus/icons-vue";
import { filterTasksApi, type TaskSimpleInfo } from "@/api/task";
import dayjs from "dayjs";

const route = useRoute();
const projectId = Number(route.params.projectId);
const tasks = ref<TaskSimpleInfo[]>([]);
const currentMonth = ref(dayjs().startOf("month"));

const weekDays = ["日", "一", "二", "三", "四", "五", "六"];

// 生成日历格子
const calendarCells = computed(() => {
  const start = currentMonth.value.startOf("month").startOf("week");
  const cells = [];
  for (let i = 0; i < 42; i++) {
    const date = start.add(i, "day");
    const dateStr = date.format("YYYY-MM-DD");
    const dayTasks = tasks.value.filter((t) => t.due_date && dayjs(t.due_date).format("YYYY-MM-DD") === dateStr);
    cells.push({
      date: dateStr,
      dayNumber: date.date(),
      isToday: date.format("YYYY-MM-DD") === dayjs().format("YYYY-MM-DD"),
      isCurrentMonth: date.month() === currentMonth.value.month(),
      tasks: dayTasks,
    });
  }
  return cells;
});

function prevMonth() { currentMonth.value = currentMonth.value.subtract(1, "month"); }
function nextMonth() { currentMonth.value = currentMonth.value.add(1, "month"); }

async function loadTasks() {
  try {
    const res = await filterTasksApi(projectId, { page: 1, page_size: 200 });
    tasks.value = res.data.items.filter((t: any) => t.due_date);
  } catch { }
}

onMounted(loadTasks);
</script>

<style lang="scss" scoped>
.calendar-page { max-width: 1200px; }
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;
  h2 { font-size: 28px; font-weight: 600; color: #1d1d1f; }
  .month-nav { display: flex; align-items: center; gap: 12px;
    .month-label { font-size: 17px; font-weight: 600; min-width: 140px; text-align: center; }
  }
}
.calendar-grid { display: grid; grid-template-columns: repeat(7, 1fr); border: 1px solid #e0e0e0; border-radius: 12px; overflow: hidden; background: #fff; }
.week-header { padding: 10px; text-align: center; font-size: 13px; font-weight: 600; color: #7a7a7a; background: #f5f5f7; border-bottom: 1px solid #e0e0e0; }
.day-cell { min-height: 100px; padding: 8px; border-right: 1px solid #f0f0f0; border-bottom: 1px solid #f0f0f0;
  &:nth-child(7n) { border-right: none; }
  &.today { background: #f0f7ff; .day-number { color: #0066cc; font-weight: 700; } }
  &.otherMonth { opacity: 0.3; }
  .day-number { font-size: 14px; font-weight: 500; color: #1d1d1f; margin-bottom: 4px; }
  .day-tasks { display: flex; flex-direction: column; gap: 2px; }
  .task-chip { font-size: 11px; padding: 2px 6px; border-radius: 4px; color: #fff; cursor: pointer; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
    &.urgent { background: #ff3b30; } &.high { background: #ff9500; }
    &.medium { background: #0066cc; } &.low { background: #34c759; }
  }
}
</style>
