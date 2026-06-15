/**
 * 任务管理 API 接口
 */
import request from "@/utils/request";

export interface TaskInfo {
  id: number;
  project_id: number;
  board_id?: number;
  parent_id?: number;
  title: string;
  description?: string;
  status: string;
  priority: string;
  assignee_id?: number;
  creator_id: number;
  sort_order: number;
  due_date?: string;
  estimated_hours?: number;
  actual_hours?: number;
  tags?: string[];
  is_completed: boolean;
  create_time: string;
  update_time: string;
  children: TaskInfo[];
  dependencies: { id: number; task_id: number; depends_on_task_id: number }[];
  logs: TaskLogInfo[];
}

export interface TaskLogInfo {
  id: number;
  task_id: number;
  user_id: number;
  action: string;
  old_value?: string;
  new_value?: string;
  comment?: string;
  create_time: string;
}

export interface TaskSimpleInfo {
  id: number;
  project_id: number;
  board_id?: number;
  parent_id?: number;
  title: string;
  status: string;
  priority: string;
  assignee_id?: number;
  sort_order: number;
  due_date?: string;
  is_completed: boolean;
  tags?: string[];
  child_count: number;
}

// ---------- 任务 CRUD ----------
export function createTaskApi(projectId: number, data: any) {
  return request.post<any, { data: TaskInfo }>(`/tasks/project/${projectId}`, data);
}

export function getTaskDetailApi(taskId: number) {
  return request.get<any, { data: TaskInfo }>(`/tasks/${taskId}`);
}

export function updateTaskApi(taskId: number, data: any) {
  return request.put<any, { data: TaskInfo }>(`/tasks/${taskId}`, data);
}

export function deleteTaskApi(taskId: number) {
  return request.delete(`/tasks/${taskId}`);
}

// ---------- 看板列任务 ----------
export function getBoardTasksApi(boardId: number) {
  return request.get<any, { data: TaskSimpleInfo[] }>(`/tasks/board/${boardId}`);
}

export function reorderTasksApi(data: { board_id: number; task_ids: number[] }) {
  return request.put("/tasks/reorder", data);
}

// ---------- 筛选 ----------
export function filterTasksApi(projectId: number, params: any) {
  return request.get<any, { data: { items: TaskSimpleInfo[]; total: number; page: number } }>(`/tasks/project/${projectId}/filter`, { params });
}

// ---------- 子任务 ----------
export function createSubtaskApi(parentId: number, data: any) {
  return request.post<any, { data: TaskInfo }>(`/tasks/${parentId}/subtask`, data);
}

// ---------- 依赖 ----------
export function addDependencyApi(taskId: number, dependsOnTaskId: number) {
  return request.post(`/tasks/${taskId}/dependencies`, { depends_on_task_id: dependsOnTaskId });
}

export function removeDependencyApi(taskId: number, depId: number) {
  return request.delete(`/tasks/${taskId}/dependencies/${depId}`);
}

// ---------- 日志 ----------
export function getTaskLogsApi(taskId: number) {
  return request.get<any, { data: TaskLogInfo[] }>(`/tasks/${taskId}/logs`);
}
