/**
 * 项目状态管理
 * 管理当前项目列表、看板、成员等
 */
import { defineStore } from "pinia";
import { ref } from "vue";

export const useProjectStore = defineStore("project", () => {
  const currentProjectId = ref<number | null>(null);

  function setCurrentProject(id: number) {
    currentProjectId.value = id;
  }

  return { currentProjectId, setCurrentProject };
});
