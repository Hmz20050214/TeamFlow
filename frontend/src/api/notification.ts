/**
 * 通知 API 接口
 */
import request from "@/utils/request";

export interface NotificationInfo {
  id: number;
  user_id: number;
  type: string;
  title: string;
  content?: string;
  related_id?: number;
  is_read: boolean;
  create_time: string;
}

export function getNotificationsApi(params: { page?: number; page_size?: number; unread_only?: boolean }) {
  return request.get<any, { data: { items: NotificationInfo[]; total: number; total_pages: number } }>("/notifications", { params });
}

export function getUnreadCountApi() {
  return request.get<any, { data: { count: number } }>("/notifications/unread-count");
}

export function markReadApi(notificationId: number) {
  return request.put(`/notifications/${notificationId}/read`);
}

export function markAllReadApi() {
  return request.put("/notifications/read-all");
}
