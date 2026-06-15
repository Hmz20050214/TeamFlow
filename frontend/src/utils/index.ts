/**
 * 通用工具函数
 */
import dayjs from "dayjs";

/** 格式化日期 */
export function formatDate(date: string | Date, format = "YYYY-MM-DD HH:mm"): string {
  return dayjs(date).format(format);
}

/** 获取当前时间戳 */
export function now(): number {
  return Date.now();
}
