import React from 'react';
import { Languages, Minus, Moon, ShieldCheck, Square, Sun, X } from 'lucide-react';
import { APP_VERSION, UI_TEXT } from '../data/mockData';
import type { RwDatabaseStatus, ThemeMode, UiLang } from '../types/audit';

export interface TitleBarProps {
  readonly rwStatus: RwDatabaseStatus;
  readonly lang: UiLang;
  readonly theme: ThemeMode;
  readonly onToggleLang: () => void;
  readonly onToggleTheme: () => void;
  readonly onGoHome: () => void;
  readonly onMinimize: () => void;
  readonly onMaximize: () => void;
  readonly onClose: () => void;
}

export const TitleBar: React.FC<TitleBarProps> = ({
  rwStatus,
  lang,
  theme,
  onToggleLang,
  onToggleTheme,
  onGoHome,
  onMinimize,
  onMaximize,
  onClose,
}) => {
  const t = UI_TEXT[lang];

  return (
    <header className="h-9 bg-surface-container-low/95 dark:bg-slate-900/95 backdrop-blur-md border-b border-outline-variant/60 dark:border-slate-800 flex items-center justify-between pl-3 pr-0 shrink-0 z-30 pywebview-drag-region">
      {/* Left App Identity */}
      <button
        type="button"
        onClick={onGoHome}
        className="flex items-center gap-2 pywebview-no-drag hover:opacity-85 transition-opacity"
      >
        <div className="w-5 h-5 rounded bg-primary-container dark:bg-sky-600 flex items-center justify-center text-on-primary shadow-sm">
          <ShieldCheck className="w-3.5 h-3.5" />
        </div>
        <span className="text-xs font-bold tracking-tight text-primary dark:text-slate-100">
          {t.appTitle}
        </span>
        <span className="text-[10px] font-mono-code text-on-surface-variant dark:text-slate-300 bg-surface-container dark:bg-slate-800 px-1.5 py-0.5 rounded border border-outline-variant/50 dark:border-slate-700">
          v{APP_VERSION}
        </span>
      </button>

      {/* Center-Right Status Pill + Quick Controls + Windows 11 Caption Buttons */}
      <div className="flex items-center gap-2 pywebview-no-drag">
        <div className="hidden sm:flex items-center gap-1.5 bg-surface-container-lowest dark:bg-slate-800/90 border border-outline-variant/70 dark:border-slate-700 rounded-full px-2.5 py-0.5 shadow-sm">
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              rwStatus.ready ? 'bg-secondary animate-pulse' : 'bg-warning'
            }`}
          />
          <span className="text-[11px] font-medium text-on-surface-variant dark:text-slate-300">
            {rwStatus.ready ? (
              <>
                {t.rwReadyPrefix}
                <span className="font-mono-code font-semibold text-on-surface dark:text-white">
                  {rwStatus.record_count.toLocaleString()}
                </span>{' '}
                {t.rwRecordsUnit}
              </>
            ) : (
              t.rwMissing
            )}
          </span>
        </div>

        <button
          type="button"
          onClick={onToggleLang}
          title="Switch EN / 中文"
          className="h-6 px-2 rounded flex items-center gap-1 text-[11px] font-medium text-on-surface-variant dark:text-slate-300 hover:bg-surface-container dark:hover:bg-slate-800 transition-colors"
        >
          <Languages className="w-3.5 h-3.5" />
          <span>{lang === 'zh' ? 'EN' : '中'}</span>
        </button>

        <button
          type="button"
          onClick={onToggleTheme}
          title="Toggle Light / Dark Theme"
          className="h-6 w-6 rounded flex items-center justify-center text-on-surface-variant dark:text-slate-300 hover:bg-surface-container dark:hover:bg-slate-800 transition-colors"
        >
          {theme === 'light' ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
        </button>

        {/* Native Windows 11 Caption Controls */}
        <div className="flex items-center h-9 ml-1">
          <button
            type="button"
            onClick={onMinimize}
            title="Minimize"
            className="w-11 h-full flex items-center justify-center text-on-surface-variant dark:text-slate-300 hover:bg-surface-container dark:hover:bg-slate-800 transition-colors"
          >
            <Minus className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={onMaximize}
            title="Maximize"
            className="w-11 h-full flex items-center justify-center text-on-surface-variant dark:text-slate-300 hover:bg-surface-container dark:hover:bg-slate-800 transition-colors"
          >
            <Square className="w-3 h-3" />
          </button>
          <button
            type="button"
            onClick={onClose}
            title="Close"
            className="w-11 h-full flex items-center justify-center text-on-surface-variant dark:text-slate-300 hover:bg-error hover:text-on-error transition-colors"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </header>
  );
};
