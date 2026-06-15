/**
 * 项目与看板 API 接口
 */
import request from "@/utils/request";

// 项目类型
export interface ProjectInfo {
  id: number;
  name: string;
  description?: string;
  status: string;
  owner_id: number;
  member_count: number;
  task_count: number;
  create_time: string;
  update_time: string;
}

// 成员类型
export interface MemberInfo {
  id: number;
  user_id: number;
  username: string;
  email: string;
  role: string;
  avatar?: string;
}

// 看板列类型
export interface BoardInfo {
  id: number;
  project_id: number;
  name: string;
  color: string;
  sort_order: number;
  create_time: string;
}

// ---------- 项目 ----------
export function createProjectApi(data: { name: string; description?: string }) {
  return request.post<any, { data: ProjectInfo }>("/projects", data);
}

export function getProjectListApi(params: { page?: number; page_size?: number; keyword?: string }) {
  return request.get<any, { data: { items: ProjectInfo[]; total: number; page: number; page_size: number; total_pages: number } }>("/projects", { params });
}

export function getProjectDetailApi(id: number) {
  return request.get<any, { data: ProjectInfo }>(`/projects/${id}`);
}

export function updateProjectApi(id: number, data: { name?: string; description?: string; status?: string }) {
  return request.put<any, { data: ProjectInfo }>(`/projects/${id}`, data);
}

// ---------- 成员 ----------
export function getMembersApi(projectId: number) {
  return request.get<any, { data: MemberInfo[] }>(`/projects/${projectId}/members`);
}

export function addMemberApi(projectId: number, data: { user_id: number; role: string }) {
  return request.post<any, { data: MemberInfo }>(`/projects/${projectId}/members`, data);
}

export function removeMemberApi(projectId: number, userId: number) {
  return request.delete(`/projects/${projectId}/members/${userId}`);
}

// ---------- 看板列 ----------
export function getBoardsApi(projectId: number) {
  return request.get<any, { data: BoardInfo[] }>(`/projects/${projectId}/boards`);
}

export function createBoardApi(projectId: number, data: { name: string; color: string }) {
  return request.post<any, { data: BoardInfo }>(`/projects/${projectId}/boards`, data);
}

export function updateBoardApi(projectId: number, boardId: number, data: { name?: string; color?: string }) {
  return request.put<any, { data: BoardInfo }>(`/projects/${projectId}/boards/${boardId}`, data);
}

export function deleteBoardApi(projectId: number, boardId: number) {
  return request.delete(`/projects/${projectId}/boards/${boardId}`);
}

export function reorderBoardsApi(projectId: number, boardIds: number[]) {
  return request.put(`/projects/${projectId}/boards/reorder`, { board_ids: boardIds });
}
