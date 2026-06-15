/**
 * AI 智能助手 API 接口
 * v2.0: 新增 ai_domain 参数支持领域化 Agent 切换
 */
import request from "@/utils/request";
import type { DomainOption } from "@/types/ai";

// ---------- 请求/响应类型 ----------
export interface GenerateProjectParams {
  name: string;
  goal: string;
  period: string;
  domain: string;
  ai_domain?: string;
}

export interface GeneratedPhase {
  phase_name: string;
  description: string;
  tasks: string[];
}

export interface GenerateProjectResult {
  phases: GeneratedPhase[];
  suggestion: string;
  error?: string;
}

export interface BreakdownTaskParams {
  task_title: string;
  task_desc: string;
  mode: "tech" | "steps" | "roles";
  ai_domain?: string;
}

export interface SubtaskItem {
  title: string;
  description: string;
  tech_category?: string;
  acceptance_criteria?: string;
  dependencies?: string[];
  deliverable?: string;
  score_weight?: string;
  common_pitfalls?: string;
  tool_recommendation?: string;
  priority: string;
  estimated_hours: number;
}

export interface BreakdownTaskResult {
  subtasks: SubtaskItem[];
  tech_stack?: string;
  risk_warnings?: string[];
  total_score_suggestion?: string;
  error?: string;
}

export interface WeeklyReportParams {
  project_name: string;
  stats: { done: number; in_progress: number; completion_rate: number };
  tasks_done: string[];
  tasks_planned: string[];
  ai_domain?: string;
}

export interface ChatParams {
  message: string;
  context?: Record<string, unknown>;
  ai_domain?: string;
}

export interface AutocompleteParams {
  title: string;
}

export interface PolishParams {
  text: string;
  style: "professional" | "friendly" | "concise";
}

// ---------- API 调用 ----------
export function generateProjectApi(data: GenerateProjectParams) {
  return request.post<any, { data: GenerateProjectResult }>("/ai/generate-project", data);
}

export function breakdownTaskApi(data: BreakdownTaskParams) {
  return request.post<any, { data: BreakdownTaskResult }>("/ai/breakdown-task", data);
}

export function weeklyReportApi(data: WeeklyReportParams) {
  return request.post<any, { data: { content: string } }>("/ai/weekly-report", data);
}

export function chatApi(data: ChatParams) {
  return request.post<any, { data: { reply: string } }>("/ai/chat", data);
}

export function autocompleteApi(data: AutocompleteParams) {
  return request.post<any, { data: { description: string } }>("/ai/autocomplete", data);
}

export function polishApi(data: PolishParams) {
  return request.post<any, { data: { polished: string } }>("/ai/polish", data);
}

/** 获取可用领域列表 */
export function getDomainsApi() {
  return request.get<any, { data: DomainOption[] }>("/ai/domains");
}
