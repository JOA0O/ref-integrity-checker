import React from 'react';
import { UI_TEXT } from '../data/mockData';
import type { RiskStatus, UiLang } from '../types/audit';

export interface RiskBadgeProps {
  readonly status: RiskStatus;
  readonly lang: UiLang;
  readonly size?: 'sm' | 'md';
}

const STYLE_MAP: Record<RiskStatus, string> = {
  VERIFIED:
    'bg-secondary-soft text-secondary-deep border-secondary/25 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-700/50',
  RETRACTED:
    'bg-error-soft text-on-error-container border-error/30 dark:bg-red-950/65 dark:text-red-300 dark:border-red-700/50',
  EXPRESSION_OF_CONCERN:
    'bg-warning-container text-on-warning-container border-warning/35 dark:bg-amber-950/60 dark:text-amber-300 dark:border-amber-700/50',
  SUSPICIOUS_FABRICATED:
    'bg-warning-soft text-on-warning-container border-warning/40 dark:bg-orange-950/65 dark:text-orange-300 dark:border-orange-700/50',
  SUSPICIOUS_MISMATCH:
    'bg-warning-soft text-warning border-warning/30 dark:bg-amber-950/50 dark:text-amber-200 dark:border-amber-700/40',
};

export const RiskBadge: React.FC<RiskBadgeProps> = ({ status, lang, size = 'sm' }) => {
  const t = UI_TEXT[lang];
  const labelMap: Record<RiskStatus, string> = {
    VERIFIED: t.statusVerified,
    RETRACTED: t.statusRetracted,
    EXPRESSION_OF_CONCERN: t.statusEoc,
    SUSPICIOUS_FABRICATED: t.statusFabricated,
    SUSPICIOUS_MISMATCH: t.statusMismatch,
  };

  const pad = size === 'md' ? 'px-2.5 py-0.5 text-[11px]' : 'px-2 py-0.5 text-[10.5px]';

  return (
    <span
      className={`inline-flex items-center whitespace-nowrap rounded-full font-semibold border ${pad} ${STYLE_MAP[status]}`}
    >
      {labelMap[status]}
    </span>
  );
};
