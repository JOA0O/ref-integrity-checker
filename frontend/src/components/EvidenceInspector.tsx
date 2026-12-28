import React from 'react';
import {
  AlertOctagon,
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  Gavel,
  Quote,
} from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { AuditRow, UiLang } from '../types/audit';
import { RiskBadge } from './RiskBadge';

export interface EvidenceInspectorProps {
  readonly row: AuditRow | null;
  readonly lang: UiLang;
}

export const EvidenceInspector: React.FC<EvidenceInspectorProps> = ({ row, lang }) => {
  const t = UI_TEXT[lang];

  if (!row) {
    return (
      <aside className="w-[370px] bg-surface-container-lowest dark:bg-slate-900 border-l border-outline-variant/70 dark:border-slate-800 flex items-center justify-center p-6 text-xs text-on-surface-variant dark:text-slate-400 shrink-0">
        Select a reference row to inspect 4-DB evidence.
      </aside>
    );
  }

  const hits = row.db_retraction_hits;
  const dbBadges: readonly { readonly key: keyof typeof hits; readonly label: string }[] = [
    { key: 'PubMed', label: 'PubMed' },
    { key: 'Crossref', label: 'Crossref' },
    { key: 'OpenAlex', label: 'OpenAlex' },
    { key: 'RetractionWatch', label: 'RetractionWatch' },
  ];

  const isRetraction =
    row.status === 'RETRACTED' || row.status === 'EXPRESSION_OF_CONCERN';
  const isSuspicious =
    row.status === 'SUSPICIOUS_FABRICATED' || row.status === 'SUSPICIOUS_MISMATCH';

  const displayTitle = row.parsed_title || row.best_title || row.raw;
  const effectiveDoi = row.best_doi || row.parsed_doi;

  const copyDoi = () => {
    if (effectiveDoi && navigator.clipboard) {
      void navigator.clipboard.writeText(effectiveDoi);
    }
  };

  return (
    <aside className="w-[370px] bg-surface-container-lowest dark:bg-slate-900 border-l border-outline-variant/70 dark:border-slate-800 flex flex-col shrink-0 overflow-hidden">
      {/* Sticky Top Verdict Header */}
      <div className="p-3.5 border-b border-outline-variant/60 dark:border-slate-800 bg-surface-container-low/45 dark:bg-slate-900/90 shrink-0">
        <div className="flex items-center justify-between mb-2">
          <span className="text-[10.5px] font-semibold uppercase tracking-wider text-on-surface-variant dark:text-slate-400">
            {t.inspectorTitle} · #{row.ref_num}
          </span>
          <RiskBadge status={row.status} lang={lang} size="md" />
        </div>

        <h2 className="text-xs font-bold text-on-surface dark:text-slate-100 leading-snug line-clamp-2">
          {displayTitle}
        </h2>

        {/* 4-Database Signal Pills */}
        <div className="flex items-center gap-1.5 mt-2.5 flex-wrap">
          {dbBadges.map((b) => {
            const flagged = hits[b.key];
            const matchedSource =
              row.best_source.toLowerCase().includes(b.key.toLowerCase()) ||
              (b.key === 'PubMed' && Boolean(row.best_pmid));

            if (flagged) {
              return (
                <span
                  key={b.key}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-error-soft dark:bg-red-950/70 text-on-error-container dark:text-red-300 text-[10px] font-semibold border border-error/30 dark:border-red-700/50"
                >
                  <Gavel className="w-3 h-3" />
                  <span>{b.label}</span>
                </span>
              );
            }
            if (matchedSource) {
              return (
                <span
                  key={b.key}
                  className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-secondary-soft dark:bg-emerald-950/60 text-secondary-deep dark:text-emerald-300 text-[10px] font-semibold border border-secondary/25 dark:border-emerald-700/40"
                >
                  <Check className="w-3 h-3" />
                  <span>{b.label}</span>
                </span>
              );
            }
            return (
              <span
                key={b.key}
                className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-surface-container/60 dark:bg-slate-800 text-on-surface-variant dark:text-slate-400 text-[10px] font-medium border border-outline-variant/50 dark:border-slate-700"
              >
                <span>{b.label}</span>
              </span>
            );
          })}
        </div>
      </div>

      {/* Scrollable Inspector Body */}
      <div className="flex-1 overflow-y-auto p-3.5 space-y-3.5 select-text">
        {/* Submitted vs Authoritative Metadata Comparison */}
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[11px] font-semibold text-on-surface dark:text-slate-100">
              {t.metaCompare}
            </span>
            <span className="text-[10px] text-on-surface-variant dark:text-slate-400">
              {t.metaSubVsAuth}
            </span>
          </div>

          <div className="border border-outline-variant/60 dark:border-slate-800 rounded-lg divide-y divide-outline-variant/40 dark:divide-slate-800 text-[11px] overflow-hidden">
            {/* Authors comparison */}
            <div
              className={`p-2.5 ${
                row.best_author_ok === false
                  ? 'bg-warning-soft/70 dark:bg-amber-950/35'
                  : 'bg-surface dark:bg-slate-950/60'
              }`}
            >
              <div className="text-[10px] font-semibold text-on-surface-variant dark:text-slate-400 uppercase">
                {t.fieldAuthors}
              </div>
              <div className="text-on-surface dark:text-slate-100 mt-0.5">
                {row.parsed_authors || '—'}
              </div>
              {row.best_author_ok === true && (
                <div className="text-secondary dark:text-emerald-400 font-medium mt-1 flex items-center gap-1">
                  <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                  <span>
                    {t.authorMatchOk} ({row.best_source})
                  </span>
                </div>
              )}
              {row.best_author_ok === false && (
                <div className="text-error dark:text-red-400 font-medium mt-1 flex items-start gap-1">
                  <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                  <span>
                    {t.authorMatchFail} {row.best_authors.slice(0, 5).join(', ') || 'N/A'}
                  </span>
                </div>
              )}
            </div>

            {/* Journal & Year */}
            <div
              className={`p-2.5 ${
                row.best_year_diff !== null && row.best_year_diff >= 3
                  ? 'bg-warning-soft/70 dark:bg-amber-950/35'
                  : 'bg-surface-container-lowest dark:bg-slate-900'
              }`}
            >
              <div className="text-[10px] font-semibold text-on-surface-variant dark:text-slate-400 uppercase">
                {t.fieldJournalYear}
              </div>
              <div className="text-on-surface dark:text-slate-100 mt-0.5">
                {row.parsed_journal || row.best_journal || '—'} •{' '}
                <span className="font-mono-code">{row.parsed_year || '—'}</span>
              </div>
              {row.best_year && row.best_year !== row.parsed_year && (
                <div className="text-warning dark:text-amber-300 font-medium mt-0.5">
                  DB: {row.best_journal || row.parsed_journal} •{' '}
                  <span className="font-mono-code">{row.best_year}</span>
                  {row.best_year_diff !== null && row.best_year_diff >= 3 && (
                    <span className="ml-1.5 font-semibold text-error dark:text-red-400">
                      ({t.yearDiffWarn} {row.best_year_diff} {t.yearsUnit})
                    </span>
                  )}
                </div>
              )}
            </div>

            {/* Volume / Pages + Similarity */}
            <div className="p-2.5 bg-surface dark:bg-slate-950/60 flex items-center justify-between gap-2">
              <div>
                <div className="text-[10px] font-semibold text-on-surface-variant dark:text-slate-400 uppercase">
                  {t.fieldVolPages}
                </div>
                <div className="font-mono-code text-on-surface dark:text-slate-100 mt-0.5">
                  {row.parsed_volume || row.parsed_pages
                    ? `${row.parsed_volume}${row.parsed_pages ? `:${row.parsed_pages}` : ''}`
                    : '—'}
                </div>
              </div>
              <div className="text-right">
                <div className="text-[10px] font-semibold text-on-surface-variant dark:text-slate-400 uppercase">
                  {t.simMetrics}
                </div>
                <div className="font-mono-code text-[11px] text-on-surface dark:text-slate-200 mt-0.5">
                  F1 {row.best_f1.toFixed(2)} · Char {row.best_char_sim.toFixed(2)}
                </div>
              </div>
            </div>

            {/* DOI / PMID */}
            <div className="p-2.5 bg-surface-container-lowest dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-semibold text-on-surface-variant dark:text-slate-400 uppercase">
                  {t.fieldDoiPmid}
                </span>
                {effectiveDoi && (
                  <button
                    type="button"
                    onClick={copyDoi}
                    className="inline-flex items-center gap-1 text-[10px] text-primary dark:text-sky-400 hover:underline"
                  >
                    <Copy className="w-3 h-3" />
                    <span>Copy</span>
                  </button>
                )}
              </div>
              <div className="font-mono-code text-primary dark:text-sky-300 mt-0.5 break-all">
                {effectiveDoi || '—'}
                {row.best_pmid ? (
                  <span className="ml-2 text-on-surface-variant dark:text-slate-400">
                    PMID:{row.best_pmid}
                  </span>
                ) : null}
              </div>
            </div>
          </div>
        </div>

        {/* Verdict Evidence Box (Retraction / Conflict / Clean) */}
        {isRetraction ? (
          <div className="bg-error-soft/80 dark:bg-red-950/40 border border-error/35 dark:border-red-800/60 rounded-lg p-3 space-y-1.5">
            <div className="flex items-center gap-1.5 text-error dark:text-red-400 font-semibold text-xs">
              <AlertOctagon className="w-4 h-4 shrink-0" />
              <span>{t.retractionBoxTitle}</span>
            </div>
            <div className="text-[11px] text-on-surface dark:text-slate-200 space-y-1">
              {row.rw_date && (
                <p>
                  <span className="font-semibold">{t.retDate}</span>{' '}
                  <span className="font-mono-code">{row.rw_date}</span>
                </p>
              )}
              {row.rw_nature && (
                <p>
                  <span className="font-semibold">{t.retNature}</span> {row.rw_nature}
                </p>
              )}
              {row.rw_reason && (
                <p>
                  <span className="font-semibold">{t.retReason}</span> {row.rw_reason}
                </p>
              )}
              {row.rw_retraction_doi && (
                <p>
                  <span className="font-semibold">{t.retNoticeDoi}</span>{' '}
                  <span className="font-mono-code text-error dark:text-red-300 break-all">
                    {row.rw_retraction_doi}
                  </span>
                </p>
              )}
              {row.retraction_signals.length > 0 && (
                <div className="pt-1 border-t border-error/20 text-[10px] font-mono-code text-on-error-container dark:text-red-200 break-all space-y-0.5">
                  {row.retraction_signals.map((sig, i) => (
                    <div key={i}>• {sig}</div>
                  ))}
                </div>
              )}
            </div>
          </div>
        ) : isSuspicious ? (
          <div className="bg-warning-soft/90 dark:bg-amber-950/40 border border-warning/40 dark:border-amber-700/60 rounded-lg p-3 space-y-1.5">
            <div className="flex items-center gap-1.5 text-on-warning-container dark:text-amber-300 font-semibold text-xs">
              <AlertTriangle className="w-4 h-4 shrink-0" />
              <span>{t.conflictBoxTitle}</span>
            </div>
            <p className="text-[11px] text-on-surface dark:text-slate-200 leading-relaxed">
              {row.risk_note}
            </p>
            {row.vp_conflict && (
              <div className="p-2 rounded bg-error-soft/70 dark:bg-red-950/50 border border-error/25 text-[10.5px] text-on-error-container dark:text-red-200">
                {row.vp_conflict}
              </div>
            )}
          </div>
        ) : (
          <div className="bg-secondary-soft/80 dark:bg-emerald-950/40 border border-secondary/30 dark:border-emerald-800/60 rounded-lg p-3 space-y-1">
            <div className="flex items-center gap-1.5 text-secondary-deep dark:text-emerald-300 font-semibold text-xs">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{t.cleanBoxTitle}</span>
            </div>
            <p className="text-[11px] text-on-surface-variant dark:text-slate-300 leading-relaxed">
              {t.cleanBoxDesc}
            </p>
          </div>
        )}

        {/* In-Text Citation Context */}
        <div>
          <div className="flex items-center justify-between mb-1.5">
            <span className="text-[11px] font-semibold text-on-surface dark:text-slate-100 flex items-center gap-1">
              <Quote className="w-3.5 h-3.5 text-on-surface-variant" />
              <span>{t.inTextTitle}</span>
            </span>
            {row.in_text_contexts.length > 0 && (
              <span className="text-[10px] font-mono-code text-on-surface-variant dark:text-slate-300 bg-surface-container dark:bg-slate-800 px-1.5 py-0.5 rounded">
                {row.in_text_contexts[0].page > 0 ? `P${row.in_text_contexts[0].page}` : 'Body'} ·{' '}
                {row.in_text_contexts[0].marker}
              </span>
            )}
          </div>
          {row.in_text_contexts.length > 0 ? (
            <div className="space-y-2">
              {row.in_text_contexts.map((ctx, idx) => (
                <div
                  key={idx}
                  className="bg-surface dark:bg-slate-950/70 border border-outline-variant/60 dark:border-slate-800 rounded-lg p-2.5 text-[11px] text-on-surface-variant dark:text-slate-300 leading-relaxed"
                >
                  <span className="font-mono-code font-semibold text-primary dark:text-sky-300 mr-1.5">
                    [{ctx.page > 0 ? `P${ctx.page} ` : ''}
                    {ctx.marker}]
                  </span>
                  <span>...{ctx.snippet}...</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-[11px] text-on-surface-variant dark:text-slate-500 italic">
              {t.noContext}
            </p>
          )}
        </div>

        {/* Raw Submitted Reference */}
        <div>
          <div className="text-[10.5px] font-semibold text-on-surface-variant dark:text-slate-400 uppercase mb-1">
            {t.rawCitation}
          </div>
          <div className="bg-surface dark:bg-slate-950/70 border border-outline-variant/50 dark:border-slate-800 rounded-lg p-2 text-[10.5px] text-on-surface-variant dark:text-slate-300 leading-relaxed break-words">
            {row.raw}
          </div>
        </div>
      </div>
    </aside>
  );
};
