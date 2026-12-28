import React from 'react';
import { AlertTriangle, BookOpen, CheckCircle2, XCircle } from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { AuditSummary, RiskFilter, UiLang } from '../types/audit';

export interface KpiCardsGridProps {
  readonly summary: AuditSummary;
  readonly activeFilter: RiskFilter;
  readonly onSelectFilter: (filter: RiskFilter) => void;
  readonly lang: UiLang;
}

export const KpiCardsGrid: React.FC<KpiCardsGridProps> = ({
  summary,
  activeFilter,
  onSelectFilter,
  lang,
}) => {
  const t = UI_TEXT[lang];
  const total = summary.total_refs || 0;
  const verifiedPct = total > 0 ? ((summary.VERIFIED / total) * 100).toFixed(1) : '0.0';
  const suspectedCount = summary.SUSPICIOUS_FABRICATED + summary.SUSPICIOUS_MISMATCH;

  const cardBase =
    'bg-surface-container-lowest dark:bg-slate-900 border rounded-lg px-3.5 py-2.5 shadow-sm flex items-center justify-between text-left transition-all hover:shadow';

  return (
    <section className="grid grid-cols-2 lg:grid-cols-4 gap-3 shrink-0">
      {/* Total */}
      <button
        type="button"
        onClick={() => onSelectFilter('ALL')}
        className={`${cardBase} ${
          activeFilter === 'ALL'
            ? 'border-primary/60 dark:border-sky-500 ring-1 ring-primary/20'
            : 'border-outline-variant/70 dark:border-slate-800'
        }`}
      >
        <div>
          <p className="text-[11px] font-medium text-on-surface-variant dark:text-slate-400">
            {t.kpiTotal}
          </p>
          <p className="text-xl font-bold font-mono-code text-on-surface dark:text-white mt-0.5">
            {total}
          </p>
        </div>
        <div className="w-8 h-8 rounded-lg bg-surface-container dark:bg-slate-800 flex items-center justify-center text-primary dark:text-sky-300">
          <BookOpen className="w-4 h-4" />
        </div>
      </button>

      {/* Verified */}
      <button
        type="button"
        onClick={() => onSelectFilter('VERIFIED')}
        className={`${cardBase} ${
          activeFilter === 'VERIFIED'
            ? 'border-secondary ring-1 ring-secondary/25'
            : 'border-outline-variant/70 dark:border-slate-800'
        }`}
      >
        <div>
          <p className="text-[11px] font-medium text-on-surface-variant dark:text-slate-400">
            {t.kpiVerified}
          </p>
          <div className="flex items-baseline gap-1.5 mt-0.5">
            <p className="text-xl font-bold font-mono-code text-secondary dark:text-emerald-400">
              {summary.VERIFIED}
            </p>
            <span className="text-[10px] font-medium text-secondary dark:text-emerald-400">
              {verifiedPct}%
            </span>
          </div>
        </div>
        <div className="w-8 h-8 rounded-lg bg-secondary-soft dark:bg-emerald-950/60 flex items-center justify-center text-secondary dark:text-emerald-400">
          <CheckCircle2 className="w-4 h-4" />
        </div>
      </button>

      {/* Retracted */}
      <button
        type="button"
        onClick={() => onSelectFilter('RETRACTED')}
        className={`${cardBase} ${
          activeFilter === 'RETRACTED'
            ? 'border-error ring-1 ring-error/25'
            : 'border-outline-variant/70 dark:border-slate-800'
        }`}
      >
        <div>
          <p className="text-[11px] font-medium text-on-surface-variant dark:text-slate-400">
            {t.kpiRetracted}
          </p>
          <div className="flex items-baseline gap-1.5 mt-0.5">
            <p className="text-xl font-bold font-mono-code text-error dark:text-red-400">
              {summary.RETRACTED}
            </p>
            {summary.EXPRESSION_OF_CONCERN > 0 && (
              <span className="text-[10px] font-semibold text-on-warning-container dark:text-amber-300 bg-warning-container dark:bg-amber-950/70 px-1.5 py-0.5 rounded">
                +{summary.EXPRESSION_OF_CONCERN} {t.kpiEocTag}
              </span>
            )}
          </div>
        </div>
        <div className="w-8 h-8 rounded-lg bg-error-soft dark:bg-red-950/60 flex items-center justify-center text-error dark:text-red-400">
          <XCircle className="w-4 h-4" />
        </div>
      </button>

      {/* Suspected Fake & Mismatch */}
      <button
        type="button"
        onClick={() => onSelectFilter('SUSPICIOUS_FABRICATED')}
        className={`${cardBase} ${
          activeFilter === 'SUSPICIOUS_FABRICATED' || activeFilter === 'SUSPICIOUS_MISMATCH'
            ? 'border-warning ring-1 ring-warning/25'
            : 'border-outline-variant/70 dark:border-slate-800'
        }`}
      >
        <div>
          <p className="text-[11px] font-medium text-on-surface-variant dark:text-slate-400">
            {t.kpiSuspected}
          </p>
          <div className="flex items-baseline gap-1.5 mt-0.5">
            <p className="text-xl font-bold font-mono-code text-warning dark:text-amber-400">
              {suspectedCount}
            </p>
            <span className="text-[10px] font-medium text-on-surface-variant dark:text-slate-400 truncate">
              {t.kpiFakeSub}
            </span>
          </div>
        </div>
        <div className="w-8 h-8 rounded-lg bg-warning-soft dark:bg-amber-950/60 flex items-center justify-center text-warning dark:text-amber-400">
          <AlertTriangle className="w-4 h-4" />
        </div>
      </button>
    </section>
  );
};
