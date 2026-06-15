/**
 * 任务状态管理
 */
import { defineStore } from "pinia";
import { ref } from "vue";

export const useTaskStore = defineStore("task", () => {
  const editingTaskId = ref<number | null>(null);

  function setEditingTask(id: number | null) {
    editingTaskId.value = id;
  }

  return { editingTaskId, setEditingTask };
});
