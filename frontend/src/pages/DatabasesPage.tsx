import React from 'react';
import { Activity, Database, RefreshCw } from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { DbConnectivityItem, RwDatabaseStatus, UiLang } from '../types/audit';

export interface DatabasesPageProps {
  readonly rwStatus: RwDatabaseStatus;
  readonly databases: readonly DbConnectivityItem[];
  readonly isUpdatingRw: boolean;
  readonly isPinging: boolean;
  readonly lang: UiLang;
  readonly onUpdateRw: () => void;
  readonly onPingDatabases: () => void;
}

export const DatabasesPage: React.FC<DatabasesPageProps> = ({
  rwStatus,
  databases,
  isUpdatingRw,
  isPinging,
  lang,
  onUpdateRw,
  onPingDatabases,
}) => {
  const t = UI_TEXT[lang];

  return (
    <main className="flex-1 p-5 overflow-y-auto space-y-4">
      <div className="flex items-center justify-between gap-3 flex-wrap">
        <div className="flex items-center gap-2">
          <Database className="w-4 h-4 text-primary dark:text-sky-400" />
          <h1 className="text-sm font-bold text-on-surface dark:text-slate-100">
            {t.dbTitle}
          </h1>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={isPinging}
            onClick={onPingDatabases}
            className="px-3 py-1.5 rounded-lg bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-primary dark:text-slate-100 text-xs font-semibold border border-outline-variant/60 dark:border-slate-700 flex items-center gap-1.5 disabled:opacity-50"
          >
            <Activity className={`w-3.5 h-3.5 ${isPinging ? 'animate-pulse' : ''}`} />
            <span>{t.dbPingBtn}</span>
          </button>
          <button
            type="button"
            disabled={isUpdatingRw}
            onClick={onUpdateRw}
            className="px-3 py-1.5 rounded-lg bg-primary-container hover:bg-primary dark:bg-sky-600 dark:hover:bg-sky-500 text-on-primary text-xs font-semibold flex items-center gap-1.5 disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isUpdatingRw ? 'animate-spin' : ''}`} />
            <span>{isUpdatingRw ? t.updatingRw : t.updateRwBtn}</span>
          </button>
        </div>
      </div>

      {/* Retraction Watch Local Snapshot Card */}
      <div className="bg-surface-container-lowest dark:bg-slate-900 border border-outline-variant/70 dark:border-slate-800 rounded-lg p-4 shadow-sm flex items-center justify-between gap-4 flex-wrap">
        <div className="space-y-1">
          <div className="text-xs font-bold text-on-surface dark:text-slate-100">
            {rwStatus.source_label}
          </div>
          <div className="text-[11px] font-mono-code text-on-surface-variant dark:text-slate-400 break-all">
            {rwStatus.file_path || 'Auto-download on first audit'}
          </div>
        </div>
        <div className="flex items-center gap-4 text-xs font-mono-code">
          <div>
            <span className="text-on-surface-variant dark:text-slate-400">Records: </span>
            <span className="font-bold text-secondary dark:text-emerald-400">
              {rwStatus.record_count.toLocaleString()}
            </span>
          </div>
          <div>
            <span className="text-on-surface-variant dark:text-slate-400">Updated: </span>
            <span className="font-semibold text-on-surface dark:text-slate-200">
              {rwStatus.updated_at || '—'}
            </span>
          </div>
        </div>
      </div>

      {/* 4 Database Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {databases.map((db) => {
          const badgeClass =
            db.status === 'offline'
              ? 'bg-error-soft text-error border-error/30 dark:bg-red-950/60 dark:text-red-300'
              : db.status === 'checking'
                ? 'bg-warning-soft text-warning border-warning/30 dark:bg-amber-950/60 dark:text-amber-300'
                : 'bg-secondary-soft text-secondary-deep border-secondary/25 dark:bg-emerald-950/60 dark:text-emerald-300';

          return (
            <div
              key={db.id}
              className="bg-surface-container-lowest dark:bg-slate-900 border border-outline-variant/70 dark:border-slate-800 rounded-lg p-4 shadow-sm space-y-2"
            >
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-xs font-bold text-on-surface dark:text-slate-100">{db.name}</h2>
                <span
                  className={`px-2 py-0.5 rounded-full text-[10.5px] font-semibold border ${badgeClass}`}
                >
                  {db.status.toUpperCase()}
                  {db.latency_ms !== null ? ` · ${db.latency_ms}ms` : ''}
                </span>
              </div>
              <p className="text-[11px] font-mono-code text-primary dark:text-sky-300 break-all">
                {db.endpoint}
              </p>
              <p className="text-[11.5px] text-on-surface-variant dark:text-slate-400 leading-relaxed">
                {db.detail}
              </p>
            </div>
          );
        })}
      </div>
    </main>
  );
};
