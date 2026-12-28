import React, { useEffect, useState } from 'react';
import { FolderOpen, Save, Settings } from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { AppSettings, UiLang } from '../types/audit';

export interface SettingsPageProps {
  readonly settings: AppSettings;
  readonly lang: UiLang;
  readonly onSave: (next: AppSettings) => void;
  readonly onPickDefaultOutputDir: () => void;
}

export const SettingsPage: React.FC<SettingsPageProps> = ({
  settings,
  lang,
  onSave,
  onPickDefaultOutputDir,
}) => {
  const t = UI_TEXT[lang];
  const [draft, setDraft] = useState<AppSettings>(settings);

  useEffect(() => {
    setDraft(settings);
  }, [settings]);

  return (
    <main className="flex-1 p-5 overflow-y-auto">
      <div className="max-w-2xl bg-surface-container-lowest dark:bg-slate-900 border border-outline-variant/70 dark:border-slate-800 rounded-lg p-5 shadow-sm space-y-4">
        <div className="flex items-center gap-2 border-b border-outline-variant/50 dark:border-slate-800 pb-3">
          <Settings className="w-4 h-4 text-primary dark:text-sky-400" />
          <h1 className="text-sm font-bold text-on-surface dark:text-slate-100">
            {t.settingsTitle}
          </h1>
        </div>

        {/* Proxy */}
        <div className="space-y-1.5">
          <label className="block text-xs font-semibold text-on-surface dark:text-slate-200">
            {t.proxyLabel}
          </label>
          <input
            type="text"
            value={draft.proxy}
            disabled={draft.no_proxy}
            onChange={(e) => setDraft({ ...draft, proxy: e.target.value })}
            placeholder="http://127.0.0.1:7890"
            className="w-full px-3 py-1.5 text-xs font-mono-code bg-surface dark:bg-slate-950 border border-outline-variant/70 dark:border-slate-700 rounded-lg text-on-surface dark:text-slate-100 disabled:opacity-50"
          />
          <p className="text-[11px] text-on-surface-variant dark:text-slate-400">{t.proxyHint}</p>
          <label className="inline-flex items-center gap-2 text-xs text-on-surface dark:text-slate-200 pt-1">
            <input
              type="checkbox"
              checked={draft.no_proxy}
              onChange={(e) => setDraft({ ...draft, no_proxy: e.target.checked })}
              className="rounded border-outline-variant"
            />
            <span>{t.noProxyLabel}</span>
          </label>
        </div>

        {/* Mailto Polite Pool */}
        <div className="space-y-1.5">
          <label className="block text-xs font-semibold text-on-surface dark:text-slate-200">
            {t.mailtoLabel}
          </label>
          <input
            type="email"
            value={draft.mailto}
            onChange={(e) => setDraft({ ...draft, mailto: e.target.value })}
            placeholder="your_email@example.org"
            className="w-full px-3 py-1.5 text-xs font-mono-code bg-surface dark:bg-slate-950 border border-outline-variant/70 dark:border-slate-700 rounded-lg text-on-surface dark:text-slate-100"
          />
          <p className="text-[11px] text-on-surface-variant dark:text-slate-400">{t.mailtoHint}</p>
        </div>

        {/* Workers */}
        <div className="space-y-1.5">
          <label className="block text-xs font-semibold text-on-surface dark:text-slate-200">
            {t.workersLabel}: <span className="font-mono-code text-primary dark:text-sky-400">{draft.workers}</span>
          </label>
          <input
            type="range"
            min={1}
            max={16}
            value={draft.workers}
            onChange={(e) => setDraft({ ...draft, workers: Number(e.target.value) })}
            className="w-full accent-primary-container dark:accent-sky-500"
          />
        </div>

        {/* Default Output Dir */}
        <div className="space-y-1.5">
          <label className="block text-xs font-semibold text-on-surface dark:text-slate-200">
            {t.outDirLabel}
          </label>
          <div className="flex items-center gap-2">
            <input
              type="text"
              value={draft.default_output_dir}
              onChange={(e) => setDraft({ ...draft, default_output_dir: e.target.value })}
              placeholder="(Auto-generate sibling folder ref_audit_<timestamp>)"
              className="flex-1 px-3 py-1.5 text-xs font-mono-code bg-surface dark:bg-slate-950 border border-outline-variant/70 dark:border-slate-700 rounded-lg text-on-surface dark:text-slate-100"
            />
            <button
              type="button"
              onClick={onPickDefaultOutputDir}
              className="px-3 py-1.5 rounded-lg bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-primary dark:text-slate-100 text-xs font-medium border border-outline-variant/60 dark:border-slate-700 flex items-center gap-1"
            >
              <FolderOpen className="w-3.5 h-3.5" />
              <span>{t.chooseDir}</span>
            </button>
          </div>
        </div>

        <div className="pt-2 flex justify-end">
          <button
            type="button"
            onClick={() => onSave(draft)}
            className="px-4 py-2 rounded-lg bg-primary-container hover:bg-primary dark:bg-sky-600 dark:hover:bg-sky-500 text-on-primary text-xs font-semibold flex items-center gap-1.5 shadow-sm transition-all active:scale-[0.98]"
          >
            <Save className="w-3.5 h-3.5" />
            <span>{t.settingsSave}</span>
          </button>
        </div>
      </div>
    </main>
  );
};
