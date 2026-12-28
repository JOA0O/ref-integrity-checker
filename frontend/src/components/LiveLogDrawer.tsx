import React, { useEffect, useRef } from 'react';
import { Trash2, X } from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import type { UiLang } from '../types/audit';

export interface LiveLogDrawerProps {
  readonly open: boolean;
  readonly logs: readonly string[];
  readonly lang: UiLang;
  readonly onClear: () => void;
  readonly onClose: () => void;
}

export const LiveLogDrawer: React.FC<LiveLogDrawerProps> = ({
  open,
  logs,
  lang,
  onClear,
  onClose,
}) => {
  const t = UI_TEXT[lang];
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (open && scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [open, logs]);

  if (!open) return null;

  return (
    <div className="fixed bottom-7 right-0 left-52 h-44 bg-inverse-surface dark:bg-slate-950 text-inverse-on-surface border-t border-outline/60 dark:border-slate-700 flex flex-col z-40 shadow-xl">
      <div className="px-3.5 py-1.5 border-b border-slate-700/80 flex items-center justify-between text-[11px] font-mono-code">
        <span className="text-inverse-primary font-semibold">[4-DB Pipeline Live Log]</span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onClear}
            className="inline-flex items-center gap-1 text-slate-300 hover:text-white transition-colors"
          >
            <Trash2 className="w-3 h-3" />
            <span>{t.clear}</span>
          </button>
          <button
            type="button"
            onClick={onClose}
            className="inline-flex items-center gap-1 text-slate-300 hover:text-white transition-colors"
          >
            <X className="w-3.5 h-3.5" />
            <span>{t.close}</span>
          </button>
        </div>
      </div>
      <div
        ref={scrollRef}
        className="flex-1 overflow-y-auto px-3.5 py-2 font-mono-code text-[11px] leading-relaxed space-y-0.5 select-text"
      >
        {logs.map((line, i) => (
          <div key={i} className="whitespace-pre-wrap break-all opacity-90">
            {line}
          </div>
        ))}
      </div>
    </div>
  );
};
