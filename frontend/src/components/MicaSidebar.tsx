import React from 'react';
import {
  Database,
  FileCheck2,
  History,
  RefreshCw,
  Search,
  Settings,
} from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { DbConnectivityItem, NavTab, UiLang } from '../types/audit';

export interface MicaSidebarProps {
  readonly activeTab: NavTab;
  readonly onSelectTab: (tab: NavTab) => void;
  readonly databases: readonly DbConnectivityItem[];
  readonly isUpdatingRw: boolean;
  readonly onUpdateRw: () => void;
  readonly lang: UiLang;
}

export const MicaSidebar: React.FC<MicaSidebarProps> = ({
  activeTab,
  onSelectTab,
  databases,
  isUpdatingRw,
  onUpdateRw,
  lang,
}) => {
  const t = UI_TEXT[lang];

  const navItems: readonly {
    readonly id: NavTab;
    readonly label: string;
    readonly icon: React.ComponentType<{ className?: string }>;
  }[] = [
    { id: 'batch', label: t.navBatch, icon: FileCheck2 },
    { id: 'lookup', label: t.navLookup, icon: Search },
    { id: 'history', label: t.navHistory, icon: History },
    { id: 'databases', label: t.navDatabases, icon: Database },
    { id: 'settings', label: t.navSettings, icon: Settings },
  ];

  const shortNames: Record<DbConnectivityItem['id'], string> = {
    pubmed: 'PubMed',
    crossref: 'Crossref',
    openalex: 'OpenAlex',
    retraction_watch: 'RetractWatch',
  };

  return (
    <aside className="w-52 mica-sidebar border-r border-outline-variant/70 dark:border-slate-800 flex flex-col justify-between shrink-0 py-3 px-2.5 z-20">
      <div className="space-y-1">
        <div className="px-2.5 pb-2 mb-1 border-b border-outline-variant/40 dark:border-slate-800">
          <p className="text-[10px] font-semibold tracking-wider text-on-surface-variant dark:text-slate-400 uppercase">
            {t.workspace}
          </p>
        </div>

        {navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectTab(item.id)}
              className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-xs transition-all duration-150 ${
                isActive
                  ? 'font-semibold text-primary dark:text-sky-300 bg-surface-container dark:bg-slate-800 border-l-2 border-primary dark:border-sky-400 shadow-sm'
                  : 'font-medium text-on-surface-variant dark:text-slate-300 hover:bg-surface-container/60 dark:hover:bg-slate-800/60 hover:text-on-surface dark:hover:text-white'
              }`}
            >
              <Icon className="w-4 h-4 shrink-0" />
              <span className="truncate">{item.label}</span>
            </button>
          );
        })}
      </div>

      {/* Bottom Pinned 4-DB Status Card */}
      <div className="bg-surface-container-lowest/85 dark:bg-slate-900/80 border border-outline-variant/60 dark:border-slate-800 rounded-lg p-2.5 space-y-2.5 shadow-sm">
        <div className="flex items-center justify-between">
          <span className="text-[10px] font-semibold text-on-surface-variant dark:text-slate-400 uppercase tracking-wider">
            {t.engineTitle}
          </span>
          <span className="text-[10px] font-mono-code text-secondary dark:text-emerald-400 font-semibold">
            {t.engineOnline}
          </span>
        </div>

        <div className="grid grid-cols-2 gap-1.5 text-[11px]">
          {databases.map((db) => {
            const dotColor =
              db.status === 'offline'
                ? 'bg-error'
                : db.status === 'checking'
                  ? 'bg-warning animate-pulse'
                  : 'bg-secondary';
            return (
              <div
                key={db.id}
                className="flex items-center gap-1.5 text-on-surface dark:text-slate-200"
              >
                <span className={`w-2 h-2 rounded-full shrink-0 ${dotColor}`} />
                <span className="truncate">{shortNames[db.id]}</span>
              </div>
            );
          })}
        </div>

        <button
          type="button"
          disabled={isUpdatingRw}
          onClick={onUpdateRw}
          className="w-full flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-lg bg-surface-container hover:bg-surface-container-high dark:bg-slate-800 dark:hover:bg-slate-700 text-primary dark:text-slate-100 text-[11px] font-semibold border border-outline-variant/60 dark:border-slate-700 transition-all active:scale-[0.98] disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isUpdatingRw ? 'animate-spin' : ''}`} />
          <span>{isUpdatingRw ? t.updatingRw : t.updateRwBtn}</span>
        </button>
      </div>
    </aside>
  );
};
