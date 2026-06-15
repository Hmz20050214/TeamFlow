/**
 * AI 领域化 Agent 类型定义
 */

/** 领域选项 */
export interface DomainOption {
  key: string;
  label: string;
}

/** 领域标识常量 */
export const AI_DOMAINS = {
  GENERAL: "general" as const,
  SOFTWARE_DEV: "software_dev" as const,
  COURSE_HOMEWORK: "course_homework" as const,
} as const;

export type AiDomain = (typeof AI_DOMAINS)[keyof typeof AI_DOMAINS];

/** 默认领域选项列表 */
export const DOMAIN_OPTIONS: DomainOption[] = [
  { key: AI_DOMAINS.GENERAL, label: "通用模式" },
  { key: AI_DOMAINS.SOFTWARE_DEV, label: "软件研发" },
  { key: AI_DOMAINS.COURSE_HOMEWORK, label: "课程设计/大作业" },
];
