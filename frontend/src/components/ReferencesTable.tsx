import React from 'react';
import {
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  FileJson,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  Search,
} from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type {
  AuditDeliverables,
  AuditRow,
  RiskFilter,
  SortDir,
  SortField,
  UiLang,
} from '../types/audit';
import { RiskBadge } from './RiskBadge';

export interface ReferencesTableProps {
  readonly rows: readonly AuditRow[];
  readonly selectedOccId: string;
  readonly searchQuery: string;
  readonly statusFilter: RiskFilter;
  readonly filterCounts: Record<RiskFilter, number>;
  readonly sortField: SortField;
  readonly sortDir: SortDir;
  readonly deliverables?: AuditDeliverables;
  readonly lang: UiLang;
  readonly onSelectRow: (occId: string) => void;
  readonly onSearchChange: (q: string) => void;
  readonly onFilterChange: (filter: RiskFilter) => void;
  readonly onSort: (field: SortField) => void;
  readonly onOpenPath: (path?: string) => void;
}

export const ReferencesTable: React.FC<ReferencesTableProps> = ({
  rows,
  selectedOccId,
  searchQuery,
  statusFilter,
  filterCounts,
  sortField,
  sortDir,
  deliverables,
  lang,
  onSelectRow,
  onSearchChange,
  onFilterChange,
  onSort,
  onOpenPath,
}) => {
  const t = UI_TEXT[lang];

  const filterSpecs: readonly { readonly id: RiskFilter; readonly label: string }[] = [
    { id: 'ALL', label: `${t.filterAll} (${filterCounts.ALL})` },
    { id: 'VERIFIED', label: `${t.statusVerified} (${filterCounts.VERIFIED})` },
    { id: 'RETRACTED', label: `${t.statusRetracted} (${filterCounts.RETRACTED})` },
    { id: 'EXPRESSION_OF_CONCERN', label: `${t.statusEoc} (${filterCounts.EXPRESSION_OF_CONCERN})` },
    { id: 'SUSPICIOUS_FABRICATED', label: `${t.statusFabricated} (${filterCounts.SUSPICIOUS_FABRICATED})` },
    { id: 'SUSPICIOUS_MISMATCH', label: `${t.statusMismatch} (${filterCounts.SUSPICIOUS_MISMATCH})` },
  ];

  const renderSortIcon = (field: SortField) => {
    if (sortField !== field) {
      return <ArrowUpDown className="w-3 h-3 opacity-40" />;
    }
    return sortDir === 'asc' ? (
      <ArrowUp className="w-3 h-3 text-primary dark:text-sky-400" />
    ) : (
      <ArrowDown className="w-3 h-3 text-primary dark:text-sky-400" />
    );
  };

  return (
    <section className="flex-1 bg-surface-container-lowest dark:bg-slate-900 border border-outline-variant/70 dark:border-slate-800 rounded-lg shadow-sm flex flex-col min-h-0 overflow-hidden">
      {/* Compact Non-Overflowing Table Utility Bar */}
      <div className="px-3.5 py-2 border-b border-outline-variant/60 dark:border-slate-800 bg-surface-container-low/40 dark:bg-slate-900/70 space-y-2 shrink-0">
        <div className="flex items-center justify-between gap-2 flex-wrap">
          <div className="relative w-60 max-w-full">
            <Search className="w-3.5 h-3.5 text-on-surface-variant dark:text-slate-400 absolute left-2.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder={t.filterPlaceholder}
              className="w-full pl-8 pr-2.5 py-1 text-xs bg-surface-container-lowest dark:bg-slate-950 border border-outline-variant/70 dark:border-slate-700 rounded-lg text-on-surface dark:text-slate-100 placeholder:text-on-surface-variant/60 dark:placeholder:text-slate-500 focus:outline-none focus:border-primary dark:focus:border-sky-500"
            />
          </div>

          {/* Export / Open Deliverables Buttons (Always visible, never clipped) */}
          <div className="flex items-center gap-1.5 flex-wrap">
            <span className="text-[10.5px] font-medium text-on-surface-variant dark:text-slate-400">
              {t.exportLabel}
            </span>
            <button
              type="button"
              onClick={() => onOpenPath(deliverables?.xlsx_path)}
              className="px-2 py-1 rounded bg-surface-container-lowest dark:bg-slate-800 hover:bg-surface-container dark:hover:bg-slate-700 border border-outline-variant/70 dark:border-slate-700 text-[11px] font-medium text-on-surface dark:text-slate-100 flex items-center gap-1 transition-colors"
            >
              <FileSpreadsheet className="w-3.5 h-3.5 text-secondary dark:text-emerald-400" />
              <span>Excel</span>
            </button>
            <button
              type="button"
              onClick={() => onOpenPath(deliverables?.docx_path)}
              className="px-2 py-1 rounded bg-surface-container-lowest dark:bg-slate-800 hover:bg-surface-container dark:hover:bg-slate-700 border border-outline-variant/70 dark:border-slate-700 text-[11px] font-medium text-on-surface dark:text-slate-100 flex items-center gap-1 transition-colors"
            >
              <FileText className="w-3.5 h-3.5 text-primary dark:text-sky-400" />
              <span>Word</span>
            </button>
            <button
              type="button"
              onClick={() => onOpenPath(deliverables?.json_path)}
              className="px-2 py-1 rounded bg-surface-container-lowest dark:bg-slate-800 hover:bg-surface-container dark:hover:bg-slate-700 border border-outline-variant/70 dark:border-slate-700 text-[11px] font-medium text-on-surface dark:text-slate-100 flex items-center gap-1 transition-colors"
            >
              <FileJson className="w-3.5 h-3.5 text-on-surface-variant dark:text-slate-300" />
              <span>JSON</span>
            </button>
            <button
              type="button"
              onClick={() => onOpenPath(deliverables?.out_dir)}
              className="px-2 py-1 rounded bg-surface-container-lowest dark:bg-slate-800 hover:bg-surface-container dark:hover:bg-slate-700 border border-outline-variant/70 dark:border-slate-700 text-[11px] font-medium text-on-surface dark:text-slate-100 flex items-center gap-1 transition-colors"
            >
              <FolderOpen className="w-3.5 h-3.5 text-warning dark:text-amber-400" />
              <span>{t.openDir}</span>
            </button>
          </div>
        </div>

        {/* Status Filter Pills Row */}
        <div className="flex items-center gap-1 flex-wrap">
          {filterSpecs.map((spec) => {
            const active = statusFilter === spec.id;
            return (
              <button
                key={spec.id}
                type="button"
                onClick={() => onFilterChange(spec.id)}
                className={`px-2.5 py-0.5 rounded-full text-[11px] whitespace-nowrap transition-all ${
                  active
                    ? 'font-semibold bg-primary-container dark:bg-sky-600 text-on-primary shadow-sm'
                    : 'font-medium text-on-surface-variant dark:text-slate-300 hover:bg-surface-container dark:hover:bg-slate-800'
                }`}
              >
                {spec.label}
              </button>
            );
          })}
        </div>
      </div>

      {/* Dense Sortable Data Table */}
      <div className="flex-1 overflow-auto">
        <table className="w-full text-left border-collapse">
          <thead className="bg-surface-container-low/80 dark:bg-slate-900/95 sticky top-0 z-10 border-b border-outline-variant/70 dark:border-slate-800 text-[10.5px] font-semibold text-on-surface-variant dark:text-slate-400 uppercase tracking-wider">
            <tr>
              <th className="py-2 pl-3.5 pr-2 w-11">
                <button
                  type="button"
                  onClick={() => onSort('ref_num')}
                  className="inline-flex items-center gap-1 hover:text-primary dark:hover:text-white"
                >
                  <span>{t.colNum}</span>
                  {renderSortIcon('ref_num')}
                </button>
              </th>
              <th className="py-2 px-2.5">
                <button
                  type="button"
                  onClick={() => onSort('title')}
                  className="inline-flex items-center gap-1 hover:text-primary dark:hover:text-white"
                >
                  <span>{t.colTitleAuthors}</span>
                  {renderSortIcon('title')}
                </button>
              </th>
              <th className="py-2 px-2.5 w-44">
                <button
                  type="button"
                  onClick={() => onSort('doi')}
                  className="inline-flex items-center gap-1 hover:text-primary dark:hover:text-white"
                >
                  <span>{t.colDoi}</span>
                  {renderSortIcon('doi')}
                </button>
              </th>
              <th className="py-2 px-2 w-16">
                <button
                  type="button"
                  onClick={() => onSort('year')}
                  className="inline-flex items-center gap-1 hover:text-primary dark:hover:text-white"
                >
                  <span>{t.colYear}</span>
                  {renderSortIcon('year')}
                </button>
              </th>
              <th className="py-2 px-2 w-24">
                <button
                  type="button"
                  onClick={() => onSort('source')}
                  className="inline-flex items-center gap-1 hover:text-primary dark:hover:text-white"
                >
                  <span>{t.colSource}</span>
                  {renderSortIcon('source')}
                </button>
              </th>
              <th className="py-2 pl-2 pr-3.5 w-28 text-right">
                <button
                  type="button"
                  onClick={() => onSort('status')}
                  className="inline-flex items-center gap-1 hover:text-primary dark:hover:text-white"
                >
                  <span>{t.colStatus}</span>
                  {renderSortIcon('status')}
                </button>
              </th>
            </tr>
          </thead>

          <tbody className="divide-y divide-outline-variant/40 dark:divide-slate-800/80 text-xs">
            {rows.map((row) => {
              const isSelected = row.occ_id === selectedOccId;
              const displayTitle = row.parsed_title || row.best_title || row.raw;
              const displayDoi = row.best_doi || row.parsed_doi || '—';
              const displayYear = row.parsed_year || row.best_year || '—';

              return (
                <tr
                  key={row.occ_id}
                  onClick={() => onSelectRow(row.occ_id)}
                  className={`cursor-pointer transition-colors ${
                    isSelected
                      ? 'bg-primary-fixed/40 dark:bg-sky-950/60 border-l-2 border-l-primary dark:border-l-sky-400'
                      : 'hover:bg-surface-container-low/70 dark:hover:bg-slate-800/60'
                  }`}
                >
                  <td className="py-2.5 pl-3.5 pr-2 font-mono-code text-on-surface-variant dark:text-slate-400 align-top">
                    {row.ref_num}
                  </td>
                  <td className="py-2.5 px-2.5 max-w-0 align-top">
                    <div
                      className="font-semibold text-on-surface dark:text-slate-100 truncate"
                      title={displayTitle}
                    >
                      {displayTitle}
                    </div>
                    <div
                      className="text-[11px] text-on-surface-variant dark:text-slate-400 truncate mt-0.5"
                      title={row.parsed_authors}
                    >
                      {row.parsed_authors || row.doc_id}
                    </div>
                  </td>
                  <td className="py-2.5 px-2.5 font-mono-code text-[11px] text-primary dark:text-sky-300 break-all align-top">
                    {displayDoi}
                  </td>
                  <td className="py-2.5 px-2 font-mono-code text-on-surface-variant dark:text-slate-300 align-top">
                    {displayYear}
                  </td>
                  <td className="py-2.5 px-2 text-[11px] text-on-surface-variant dark:text-slate-300 align-top">
                    {row.best_source || 'NONE'}
                  </td>
                  <td className="py-2.5 pl-2 pr-3.5 text-right align-top">
                    <RiskBadge status={row.status} lang={lang} />
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
};
