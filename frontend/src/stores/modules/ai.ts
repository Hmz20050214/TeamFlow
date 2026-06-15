/**
 * AI 领域状态管理 (Pinia)
 * 管理当前选中的 AI 领域、可用领域列表
 */
import { defineStore } from "pinia";
import { ref, computed } from "vue";
import { getDomainsApi } from "@/api/ai";
import { DOMAIN_OPTIONS, type DomainOption } from "@/types/ai";

export const useAiStore = defineStore("ai", () => {
  // ---------- 状态 ----------
  const currentDomain = ref<string>(localStorage.getItem("ai_domain") || "general");
  const domainOptions = ref<DomainOption[]>([...DOMAIN_OPTIONS]);
  const domainsLoaded = ref(false);

  // ---------- 计算属性 ----------
  const currentDomainLabel = computed(() => {
    const opt = domainOptions.value.find((d) => d.key === currentDomain.value);
    return opt?.label || "通用模式";
  });

  // ---------- 方法 ----------
  function setDomain(domain: string) {
    currentDomain.value = domain;
    localStorage.setItem("ai_domain", domain);
  }

  async function fetchDomains() {
    if (domainsLoaded.value) return;
    try {
      const res = await getDomainsApi();
      if (res.data && res.data.length > 0) {
        domainOptions.value = res.data;
      }
    } catch {
      // 后端不可用时使用默认选项
    } finally {
      domainsLoaded.value = true;
    }
  }

  return {
    currentDomain,
    domainOptions,
    domainsLoaded,
    currentDomainLabel,
    setDomain,
    fetchDomains,
  };
});
