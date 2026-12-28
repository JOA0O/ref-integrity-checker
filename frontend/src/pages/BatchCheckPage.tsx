import React from 'react';
import { EvidenceInspector } from '../components/EvidenceInspector';
import { ImportActionBar } from '../components/ImportActionBar';
import { KpiCardsGrid } from '../components/KpiCardsGrid';
import { ReferencesTable } from '../components/ReferencesTable';
import { UI_TEXT } from '../data/mockData';
import { useTableFilterSort } from '../hooks/useTableFilterSort';
import type {
  AppSettings,
  AuditResult,
  AuditRow,
  UiLang,
} from '../types/audit';

export interface BatchCheckPageProps {
  readonly isDemoData: boolean;
  readonly inputPath: string;
  readonly doiQuery: string;
  readonly settings: AppSettings;
  readonly isRunning: boolean;
  readonly auditResult: AuditResult;
  readonly selectedRow: AuditRow | null;
  readonly selectedOccId: string;
  readonly lang: UiLang;
  readonly onChangeDoi: (val: string) => void;
  readonly onToggleSetting: (key: 'recursive' | 'resume' | 'skip_context') => void;
  readonly onPickFile: () => void;
  readonly onPickFolder: () => void;
  readonly onDropFiles: (files: FileList) => void;
  readonly onRunAudit: () => void;
  readonly onSelectRow: (occId: string) => void;
  readonly onOpenPath: (path?: string) => void;
}

export const BatchCheckPage: React.FC<BatchCheckPageProps> = ({
  isDemoData,
  inputPath,
  doiQuery,
  settings,
  isRunning,
  auditResult,
  selectedRow,
  selectedOccId,
  lang,
  onChangeDoi,
  onToggleSetting,
  onPickFile,
  onPickFolder,
  onDropFiles,
  onRunAudit,
  onSelectRow,
  onOpenPath,
}) => {
  const t = UI_TEXT[lang];
  const {
    searchQuery,
    setSearchQuery,
    statusFilter,
    setStatusFilter,
    sortField,
    sortDir,
    handleSort,
    filteredRows,
    counts,
  } = useTableFilterSort(auditResult.rows);

  return (
    <div className="flex-1 flex min-h-0 overflow-hidden">
      {/* Center Main Workspace */}
      <main className="flex-1 flex flex-col min-w-0 p-3.5 gap-3 overflow-hidden">
        {isDemoData && (
          <div className="px-3 py-1.5 rounded-lg bg-primary-fixed/50 dark:bg-sky-950/50 border border-primary/20 dark:border-sky-800/60 text-[11px] text-primary dark:text-sky-200 shrink-0">
            {t.demoBanner}
          </div>
        )}

        <ImportActionBar
          inputPath={inputPath}
          doiQuery={doiQuery}
          settings={settings}
          isRunning={isRunning}
          lang={lang}
          onChangeDoi={onChangeDoi}
          onToggleSetting={onToggleSetting}
          onPickFile={onPickFile}
          onPickFolder={onPickFolder}
          onDropFiles={onDropFiles}
          onRunAudit={onRunAudit}
        />

        <KpiCardsGrid
          summary={auditResult.summary}
          activeFilter={statusFilter}
          onSelectFilter={setStatusFilter}
          lang={lang}
        />

        <ReferencesTable
          rows={filteredRows}
          selectedOccId={selectedOccId}
          searchQuery={searchQuery}
          statusFilter={statusFilter}
          filterCounts={counts}
          sortField={sortField}
          sortDir={sortDir}
          deliverables={auditResult.deliverables}
          lang={lang}
          onSelectRow={onSelectRow}
          onSearchChange={setSearchQuery}
          onFilterChange={setStatusFilter}
          onSort={handleSort}
          onOpenPath={onOpenPath}
        />
      </main>

      {/* Right Docked Evidence Inspector Drawer */}
      <EvidenceInspector row={selectedRow} lang={lang} />
    </div>
  );
};
