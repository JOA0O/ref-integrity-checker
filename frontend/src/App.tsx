import React, { useState } from 'react';
import { LiveLogDrawer } from './components/LiveLogDrawer';
import { MicaSidebar } from './components/MicaSidebar';
import { StatusFooter } from './components/StatusFooter';
import { TitleBar } from './components/TitleBar';
import { useAuditWorkspace } from './hooks/useAuditWorkspace';
import { useThemeAndLang } from './hooks/useThemeAndLang';
import { BatchCheckPage } from './pages/BatchCheckPage';
import { DatabasesPage } from './pages/DatabasesPage';
import { HistoryPage } from './pages/HistoryPage';
import { SettingsPage } from './pages/SettingsPage';
import { SingleLookupPage } from './pages/SingleLookupPage';
import { desktopApi } from './services/api';
import type { NavTab } from './types/audit';

export interface AppProps {
  readonly initialTab?: NavTab;
}

export const App: React.FC<AppProps> = ({ initialTab = 'batch' }) => {
  const [activeTab, setActiveTab] = useState<NavTab>(initialTab);
  const { theme, lang, toggleTheme, toggleLang } = useThemeAndLang();
  const ws = useAuditWorkspace();

  const handleToggleOption = (key: 'recursive' | 'resume' | 'skip_context') => {
    const next = { ...ws.settings, [key]: !ws.settings[key] };
    void ws.handleSaveSettings(next);
  };

  return (
    <div className="h-screen w-screen overflow-hidden flex flex-col bg-surface dark:bg-slate-950 text-on-surface dark:text-slate-100">
      <TitleBar
        rwStatus={ws.rwStatus}
        lang={lang}
        theme={theme}
        onToggleLang={toggleLang}
        onToggleTheme={toggleTheme}
        onGoHome={() => setActiveTab('batch')}
        onMinimize={() => void desktopApi.windowMinimize()}
        onMaximize={() => void desktopApi.windowToggleMaximize()}
        onClose={() => void desktopApi.windowClose()}
      />

      <div className="flex flex-1 min-h-0 overflow-hidden">
        <MicaSidebar
          activeTab={activeTab}
          onSelectTab={setActiveTab}
          databases={ws.databases}
          isUpdatingRw={ws.isUpdatingRw}
          onUpdateRw={() => void ws.handleUpdateRwDb()}
          lang={lang}
        />

        <div className="flex-1 flex flex-col min-w-0 bg-surface dark:bg-slate-950">
          {activeTab === 'batch' && (
            <BatchCheckPage
              isDemoData={ws.isDemoData}
              inputPath={ws.inputPath}
              doiQuery={ws.doiQuery}
              settings={ws.settings}
              isRunning={ws.isRunning}
              auditResult={ws.auditResult}
              selectedRow={ws.selectedRow}
              selectedOccId={ws.selectedOccId}
              lang={lang}
              onChangeDoi={ws.setDoiQuery}
              onToggleSetting={handleToggleOption}
              onPickFile={() => void ws.handlePickFile()}
              onPickFolder={() => void ws.handlePickFolder()}
              onDropFiles={(files) => void ws.handleDropFiles(files)}
              onRunAudit={() => void ws.handleRunBatchAudit()}
              onSelectRow={ws.setSelectedOccId}
              onOpenPath={(p) => void ws.handleOpenPath(p)}
            />
          )}

          {activeTab === 'lookup' && (
            <SingleLookupPage
              isRunning={ws.isRunning}
              latestRow={ws.selectedRow}
              lang={lang}
              onRunSingleLookup={(q) => void ws.handleRunSingleLookup(q)}
            />
          )}

          {activeTab === 'history' && (
            <HistoryPage
              history={ws.history}
              lang={lang}
              onLoadItem={async (item) => {
                const ok = await ws.handleLoadHistoryItem(item);
                if (ok) setActiveTab('batch');
              }}
              onOpenPath={(p) => void ws.handleOpenPath(p)}
            />
          )}

          {activeTab === 'databases' && (
            <DatabasesPage
              rwStatus={ws.rwStatus}
              databases={ws.databases}
              isUpdatingRw={ws.isUpdatingRw}
              isPinging={ws.isPingingDb}
              lang={lang}
              onUpdateRw={() => void ws.handleUpdateRwDb()}
              onPingDatabases={() => void ws.handlePingDatabases()}
            />
          )}

          {activeTab === 'settings' && (
            <SettingsPage
              settings={ws.settings}
              lang={lang}
              onSave={(next) => void ws.handleSaveSettings(next)}
              onPickDefaultOutputDir={() => void ws.handlePickDefaultOutputDir()}
            />
          )}

          <StatusFooter
            isRunning={ws.isRunning || ws.isUpdatingRw}
            stageText={ws.stageText}
            totalRefs={ws.auditResult.summary.total_refs}
            elapsedSec={ws.auditResult.summary.elapsed_sec}
            logOpen={ws.logOpen}
            lang={lang}
            onToggleLog={() => ws.setLogOpen(!ws.logOpen)}
          />
        </div>
      </div>

      <LiveLogDrawer
        open={ws.logOpen}
        logs={ws.logs}
        lang={lang}
        onClear={ws.clearLogs}
        onClose={() => ws.setLogOpen(false)}
      />

      {ws.toastMsg && (
        <div className="fixed bottom-10 right-5 z-50 px-3.5 py-2 rounded-lg bg-primary-container dark:bg-sky-700 text-on-primary text-xs font-medium shadow-lg border border-primary/20">
          {ws.toastMsg}
        </div>
      )}
    </div>
  );
};

export default App;
