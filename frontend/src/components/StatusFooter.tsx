import React from 'react';
import { Terminal } from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { UiLang } from '../types/audit';

export interface StatusFooterProps {
  readonly isRunning: boolean;
  readonly stageText: string;
  readonly totalRefs: number;
  readonly elapsedSec: number;
  readonly logOpen: boolean;
  readonly lang: UiLang;
  readonly onToggleLog: () => void;
}

export const StatusFooter: React.FC<StatusFooterProps> = ({
  isRunning,
  stageText,
  totalRefs,
  elapsedSec,
  logOpen,
  lang,
  onToggleLog,
}) => {
  const t = UI_TEXT[lang];

  return (
    <footer className="h-7 bg-surface-container-low dark:bg-slate-900 border-t border-outline-variant/70 dark:border-slate-800 px-3.5 flex items-center justify-between text-[11px] text-on-surface-variant dark:text-slate-400 shrink-0 z-30">
      <div className="flex items-center gap-3 min-w-0">
        <div className="flex items-center gap-1.5 min-w-0">
          <span
            className={`w-2 h-2 rounded-full shrink-0 ${
              isRunning ? 'bg-warning animate-pulse' : 'bg-secondary'
            }`}
          />
          <span className="font-medium text-on-surface dark:text-slate-200 truncate">
            {isRunning ? t.statusRunning : t.statusDone}:
          </span>
          <span className="truncate">
            {isRunning ? stageText : `4-DB Cross-Verification (${totalRefs})`}
          </span>
        </div>
        <span className="text-outline-variant dark:text-slate-700">|</span>
        <span className="font-mono-code shrink-0">
          {t.elapsed}: {elapsedSec.toFixed(1)}s
        </span>
      </div>

      <button
        type="button"
        onClick={onToggleLog}
        className={`flex items-center gap-1 px-2 py-0.5 rounded font-medium transition-colors ${
          logOpen
            ? 'bg-primary-container text-on-primary dark:bg-sky-600'
            : 'hover:bg-surface-container dark:hover:bg-slate-800 text-primary dark:text-sky-300'
        }`}
      >
        <Terminal className="w-3.5 h-3.5" />
        <span>{t.liveLog}</span>
      </button>
    </footer>
  );
};
