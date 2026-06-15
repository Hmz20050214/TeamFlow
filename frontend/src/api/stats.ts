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
