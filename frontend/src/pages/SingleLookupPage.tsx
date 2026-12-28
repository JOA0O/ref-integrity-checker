import React, { useState } from 'react';
import { Loader2, Search, Sparkles } from 'lucide-react';
import { EvidenceInspector } from '../components/EvidenceInspector';
import { UI_TEXT } from '../data/mockData';
import type { AuditRow, UiLang } from '../types/audit';

export interface SingleLookupPageProps {
  readonly isRunning: boolean;
  readonly latestRow: AuditRow | null;
  readonly lang: UiLang;
  readonly onRunSingleLookup: (query: string) => void;
}

const SAMPLE_QUERIES: readonly { readonly label: string; readonly value: string }[] = [
  {
    label: 'Surgisphere 2020 Lancet (Retracted DOI)',
    value: '10.1016/S0140-6736(20)31180-6',
  },
  {
    label: 'AlphaFold2 2021 Nature (Verified)',
    value:
      'Jumper J, Evans R, Pritzel A, Green T, Figurnov M, et al. Highly accurate protein structure prediction with AlphaFold. Nature 2021;596(7873):583-589.',
  },
  {
    label: 'Volume/Page Hijacking Fake (AI Hallucination)',
    value:
      'Montague EL, Ramirez C. CRISPR-guided photonic metamaterials for deep-tissue optogenetic cardiac pacing. Nature 2021;596(7873):583-589.',
  },
];

export const SingleLookupPage: React.FC<SingleLookupPageProps> = ({
  isRunning,
  latestRow,
  lang,
  onRunSingleLookup,
}) => {
  const t = UI_TEXT[lang];
  const [query, setQuery] = useState('');

  return (
    <div className="flex-1 flex min-h-0 overflow-hidden">
      <main className="flex-1 p-5 overflow-y-auto space-y-4">
        <div className="bg-surface-container-lowest dark:bg-slate-900 border border-outline-variant/70 dark:border-slate-800 rounded-lg p-5 shadow-sm space-y-3">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-surface-container dark:bg-slate-800 flex items-center justify-center text-primary dark:text-sky-300">
              <Search className="w-4 h-4" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-on-surface dark:text-slate-100">
                {t.singleTitle}
              </h1>
              <p className="text-xs text-on-surface-variant dark:text-slate-400 mt-0.5">
                {t.singleDesc}
              </p>
            </div>
          </div>

          <textarea
            rows={4}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.singlePlaceholder}
            className="w-full p-3 text-xs font-mono-code bg-surface dark:bg-slate-950 border border-outline-variant/70 dark:border-slate-700 rounded-lg text-on-surface dark:text-slate-100 placeholder:text-on-surface-variant/60 dark:placeholder:text-slate-500 focus:outline-none focus:border-primary dark:focus:border-sky-500 focus:ring-1 focus:ring-primary"
          />

          <div className="flex items-center justify-between gap-3 flex-wrap">
            <div className="flex items-center gap-1.5 flex-wrap">
              <Sparkles className="w-3.5 h-3.5 text-on-surface-variant dark:text-slate-400" />
              {SAMPLE_QUERIES.map((s) => (
                <button
                  key={s.label}
                  type="button"
                  onClick={() => setQuery(s.value)}
                  className="px-2.5 py-1 rounded-full text-[11px] font-medium bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-primary dark:text-sky-200 border border-outline-variant/60 dark:border-slate-700 transition-colors"
                >
                  {s.label}
                </button>
              ))}
            </div>

            <button
              type="button"
              disabled={isRunning || !query.trim()}
              onClick={() => onRunSingleLookup(query)}
              className="px-4 py-2 rounded-lg bg-primary-container hover:bg-primary dark:bg-sky-600 dark:hover:bg-sky-500 text-on-primary text-xs font-semibold flex items-center gap-1.5 shadow-sm transition-all active:scale-[0.98] disabled:opacity-50"
            >
              {isRunning ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Search className="w-3.5 h-3.5" />
              )}
              <span>{isRunning ? t.runningCheck : t.singleRun}</span>
            </button>
          </div>
        </div>
      </main>

      <EvidenceInspector row={latestRow} lang={lang} />
    </div>
  );
};
