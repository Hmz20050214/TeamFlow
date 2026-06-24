/**
 * 数据驾驶舱 API
 */
import request from "@/utils/request";

export function getProjectOverviewApi(projectId: number) {
  return request.get<any, { data: { total_tasks: number; completion_rate: number; overdue: number; status_distribution: Record<string, number> } }>(`/stats/project/${projectId}/overview`);
}

export function getTaskTrendApi(projectId: number, days = 14) {
  return request.get<any, { data: { trend: { date: string; completed: number }[] } }>(`/stats/project/${projectId}/trend`, { params: { days } });
}

export function getMemberWorkloadApi(projectId: number) {
  return request.get<any, { data: { workload: { user_id: number; username: string; task_count: number }[] } }>(`/stats/project/${projectId}/member-workload`);
}

export function getBurndownApi(projectId: number, days = 14) {
  return request.get<any, { data: { burndown: { date: string; remaining: number; ideal: number }[]; total: number } }>(`/stats/project/${projectId}/burndown`, { params: { days } });
}

export interface RiskAlert {
  level: "success" | "low" | "medium" | "high";
  title: string;
  message: string;
  count: number;
  tasks?: any[];
  members?: any[];
}

export interface ProjectHealth {
  score: number;
  level: "excellent" | "good" | "warning" | "danger";
  summary: string;
  components: {
    progress: number;
    schedule: number;
    workload: number;
    collaboration: number;
  };
  metrics: {
    total_tasks: number;
    done_tasks: number;
    open_tasks: number;
    overdue_tasks: number;
    due_soon_tasks: number;
    blocked_tasks: number;
    unassigned_tasks: number;
  };
  member_profiles: MemberProfile[];
}

export interface MemberProfile {
  user_id: number;
  username: string;
  email?: string;
  role?: string;
  skill_tags: string[];
  open_tasks: number;
  done_tasks: number;
  overdue_tasks: number;
  estimated_hours: number;
  load_level?: "normal" | "high";
}

export interface AssignmentCandidate {
  user_id: number;
  username: string;
  skill_tags: string[];
  score: number;
  open_tasks: number;
  estimated_hours: number;
  matched_skills: string[];
  reasons: string[];
}

export interface AssignmentSuggestion {
  task_id: number;
  title: string;
  priority: string;
  due_date: string | null;
  current_assignee_id: number | null;
  task_keywords: string[];
  candidates: AssignmentCandidate[];
}

export function getRiskAlertsApi(projectId: number) {
  return request.get<any, { data: { alerts: RiskAlert[] } }>(`/stats/project/${projectId}/risk-alerts`);
}

export function getProjectHealthApi(projectId: number) {
  return request.get<any, { data: ProjectHealth }>(`/stats/project/${projectId}/health`);
}

export function getSmartAssignmentApi(projectId: number) {
  return request.get<any, { data: { suggestions: AssignmentSuggestion[]; member_profiles: MemberProfile[] } }>(`/stats/project/${projectId}/smart-assignment`);
}
