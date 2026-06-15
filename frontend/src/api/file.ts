/**
 * 文件管理 API 接口
 */
import request from "@/utils/request";

export interface FileInfo {
  id: number;
  project_id: number;
  task_id?: number;
  uploader_id: number;
  filename: string;
  file_size: number;
  mime_type?: string;
  version: number;
  is_deleted: boolean;
  create_time: string;
}

export interface FileVersionInfo {
  id: number;
  file_id: number;
  version: number;
  file_size: number;
  uploader_id: number;
  create_time: string;
}

export function uploadFileApi(projectId: number, file: File, taskId?: number) {
  const form = new FormData();
  form.append("file", file);
  return request.post<any, { data: FileInfo }>(`/files/upload/${projectId}${taskId ? `?task_id=${taskId}` : ""}`, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
}

export function getDownloadUrlApi(fileId: number) {
  return request.get<any, { data: { url: string } }>(`/files/${fileId}/download`);
}

export function deleteFileApi(fileId: number) {
  return request.delete(`/files/${fileId}`);
}

export function getProjectFilesApi(projectId: number) {
  return request.get<any, { data: FileInfo[] }>(`/files/project/${projectId}`);
}

export function uploadNewVersionApi(fileId: number, file: File) {
  const form = new FormData();
  form.append("file", file);
  return request.post<any, { data: FileInfo }>(`/files/${fileId}/versions`, form, {
    headers: { "Content-Type": "multipart/form-data" },
  });
}

export function getFileVersionsApi(fileId: number) {
  return request.get<any, { data: FileVersionInfo[] }>(`/files/${fileId}/versions`);
}

export function rollbackVersionApi(fileId: number, version: number) {
  return request.post<any, { data: FileInfo }>(`/files/${fileId}/versions/${version}/rollback`);
}
