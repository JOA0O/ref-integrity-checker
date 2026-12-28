import React, { useState } from 'react';
import { FolderOpen, FileUp, Hash, Loader2, Play, UploadCloud } from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { AppSettings, UiLang } from '../types/audit';

export interface ImportActionBarProps {
  readonly inputPath: string;
  readonly doiQuery: string;
  readonly settings: AppSettings;
  readonly isRunning: boolean;
  readonly lang: UiLang;
  readonly onChangeDoi: (val: string) => void;
  readonly onToggleSetting: (key: 'recursive' | 'resume' | 'skip_context') => void;
  readonly onPickFile: () => void;
  readonly onPickFolder: () => void;
  readonly onDropFiles: (files: FileList) => void;
  readonly onRunAudit: () => void;
}

export const ImportActionBar: React.FC<ImportActionBarProps> = ({
  inputPath,
  doiQuery,
  settings,
  isRunning,
  lang,
  onChangeDoi,
  onToggleSetting,
  onPickFile,
  onPickFolder,
  onDropFiles,
  onRunAudit,
}) => {
  const t = UI_TEXT[lang];
  const [dragOver, setDragOver] = useState(false);

  const chipClass = (active: boolean) =>
    active
      ? 'text-[10.5px] font-medium px-2 py-0.5 rounded-full bg-primary-fixed text-on-primary-fixed border border-primary/25 dark:bg-sky-900/60 dark:text-sky-200 dark:border-sky-600/40 transition-all'
      : 'text-[10.5px] font-medium px-2 py-0.5 rounded-full bg-surface-container/60 text-on-surface-variant border border-outline-variant/60 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700 transition-all';

  return (
    <section className="grid grid-cols-12 gap-3 shrink-0">
      {/* Left Zone: Drag-and-Drop Import Bar */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            onDropFiles(e.dataTransfer.files);
          }
        }}
        className={`col-span-12 xl:col-span-7 bg-surface-container-lowest dark:bg-slate-900 border border-dashed rounded-lg px-3.5 py-2.5 flex items-center justify-between gap-3 transition-colors ${
          dragOver
            ? 'border-primary bg-primary-fixed/30 dark:border-sky-400 dark:bg-sky-950/40'
            : 'border-outline/60 dark:border-slate-700 hover:border-primary/60 dark:hover:border-sky-500/60'
        }`}
      >
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-lg bg-surface-container dark:bg-slate-800 flex items-center justify-center text-primary dark:text-sky-300 shrink-0">
            <UploadCloud className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <p
              className="text-xs font-semibold text-on-surface dark:text-slate-100 truncate"
              title={inputPath || t.dropTitle}
            >
              {inputPath ? `${t.selectedPathPrefix}${inputPath}` : t.dropTitle}
            </p>
            <div className="flex items-center gap-1.5 mt-1 flex-wrap">
              <button
                type="button"
                onClick={() => onToggleSetting('recursive')}
                className={chipClass(settings.recursive)}
              >
                {t.optRecursive}
              </button>
              <button
                type="button"
                onClick={() => onToggleSetting('resume')}
                className={chipClass(settings.resume)}
              >
                {t.optResume}
              </button>
              <button
                type="button"
                onClick={() => onToggleSetting('skip_context')}
                className={chipClass(!settings.skip_context)}
              >
                {t.optContext}
              </button>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            disabled={isRunning}
            onClick={onPickFile}
            className="px-2.5 py-1.5 rounded-lg bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-primary dark:text-slate-100 text-xs font-medium border border-outline-variant/60 dark:border-slate-700 flex items-center gap-1 transition-all active:scale-[0.98] disabled:opacity-50"
          >
            <FileUp className="w-3.5 h-3.5" />
            <span>{t.selectFile}</span>
          </button>
          <button
            type="button"
            disabled={isRunning}
            onClick={onPickFolder}
            className="px-2.5 py-1.5 rounded-lg bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-primary dark:text-slate-100 text-xs font-medium border border-outline-variant/60 dark:border-slate-700 flex items-center gap-1 transition-all active:scale-[0.98] disabled:opacity-50"
          >
            <FolderOpen className="w-3.5 h-3.5" />
            <span>{t.selectFolder}</span>
          </button>
        </div>
      </div>

      {/* Right Zone: Inline DOI Quick-Search & Primary CTA */}
      <div className="col-span-12 xl:col-span-5 bg-surface-container-lowest dark:bg-slate-900 border border-outline-variant/70 dark:border-slate-800 rounded-lg px-3.5 py-2.5 flex items-center gap-2 shadow-sm">
        <div className="flex-1 relative min-w-0">
          <Hash className="w-3.5 h-3.5 text-on-surface-variant dark:text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={doiQuery}
            onChange={(e) => onChangeDoi(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') onRunAudit();
            }}
            placeholder={t.doiPlaceholder}
            className="w-full pl-8 pr-2.5 py-1.5 text-xs font-mono-code bg-surface dark:bg-slate-950 border border-outline-variant/70 dark:border-slate-700 rounded-lg text-on-surface dark:text-slate-100 placeholder:text-on-surface-variant/60 dark:placeholder:text-slate-500 focus:outline-none focus:border-primary dark:focus:border-sky-500 focus:ring-1 focus:ring-primary dark:focus:ring-sky-500"
          />
        </div>
        <button
          type="button"
          disabled={isRunning}
          onClick={onRunAudit}
          className="px-3.5 py-1.5 rounded-lg bg-primary-container hover:bg-primary dark:bg-sky-600 dark:hover:bg-sky-500 text-on-primary text-xs font-semibold flex items-center gap-1.5 shadow-sm transition-all active:scale-[0.98] shrink-0 disabled:opacity-60"
        >
          {isRunning ? (
            <Loader2 className="w-3.5 h-3.5 animate-spin" />
          ) : (
            <Play className="w-3.5 h-3.5 fill-current" />
          )}
          <span>{isRunning ? t.runningCheck : t.runCheck}</span>
        </button>
      </div>
    </section>
  );
};
