import React from 'react';
import {
  Clock,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  History,
  Upload,
} from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { HistoryItem, UiLang } from '../types/audit';

export interface HistoryPageProps {
  readonly history: readonly HistoryItem[];
  readonly lang: UiLang;
  readonly onLoadItem: (item: HistoryItem) => void;
  readonly onOpenPath: (path?: string) => void;
}

export const HistoryPage: React.FC<HistoryPageProps> = ({
  history,
  lang,
  onLoadItem,
  onOpenPath,
}) => {
  const t = UI_TEXT[lang];

  return (
    <main className="flex-1 p-5 overflow-y-auto space-y-4">
      <div className="flex items-center gap-2">
        <History className="w-4 h-4 text-primary dark:text-sky-400" />
        <h1 className="text-sm font-bold text-on-surface dark:text-slate-100">
          {t.historyTitle}
        </h1>
      </div>

      {history.length === 0 ? (
        <div className="bg-surface-container-lowest dark:bg-slate-900 border border-outline-variant/70 dark:border-slate-800 rounded-lg p-10 text-center text-xs text-on-surface-variant dark:text-slate-400">
          {t.historyEmpty}
        </div>
      ) : (
        <div className="space-y-2.5">
          {history.map((item) => {
            const s = item.summary;
            return (
              <div
                key={item.id}
                className="bg-surface-container-lowest dark:bg-slate-900 border border-outline-variant/70 dark:border-slate-800 rounded-lg p-3.5 shadow-sm flex items-center justify-between gap-4 flex-wrap"
              >
                <div className="min-w-0 space-y-1">
                  <div className="text-xs font-bold text-on-surface dark:text-slate-100 truncate">
                    {item.input_label}
                  </div>
                  <div className="flex items-center gap-3 text-[11px] text-on-surface-variant dark:text-slate-400 flex-wrap font-mono-code">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="w-3 h-3" />
                      {item.timestamp}
                    </span>
                    <span>Total: {s.total_refs}</span>
                    <span className="text-secondary dark:text-emerald-400">
                      Verified: {s.VERIFIED}
                    </span>
                    <span className="text-error dark:text-red-400">
                      Retracted: {s.RETRACTED}
                    </span>
                    <span className="text-warning dark:text-amber-400">
                      Fake/Mismatch: {s.SUSPICIOUS_FABRICATED + s.SUSPICIOUS_MISMATCH}
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    onClick={() => onLoadItem(item)}
                    className="px-2.5 py-1.5 rounded-lg bg-primary-container hover:bg-primary dark:bg-sky-600 dark:hover:bg-sky-500 text-on-primary text-[11px] font-semibold flex items-center gap-1"
                  >
                    <Upload className="w-3.5 h-3.5" />
                    <span>{t.historyLoad}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => onOpenPath(item.deliverables.xlsx_path)}
                    className="p-1.5 rounded-lg bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-secondary dark:text-emerald-400 border border-outline-variant/60 dark:border-slate-700"
                    title="Open Excel"
                  >
                    <FileSpreadsheet className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onOpenPath(item.deliverables.docx_path)}
                    className="p-1.5 rounded-lg bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-primary dark:text-sky-400 border border-outline-variant/60 dark:border-slate-700"
                    title="Open Word"
                  >
                    <FileText className="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => onOpenPath(item.deliverables.out_dir)}
                    className="p-1.5 rounded-lg bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-warning dark:text-amber-400 border border-outline-variant/60 dark:border-slate-700"
                    title="Open Output Folder"
                  >
                    <FolderOpen className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </main>
  );
};
