import type {
  AppSettings,
  AuditResult,
  DbConnectivityItem,
  HistoryItem,
  JobProgress,
  RwDatabaseStatus,
} from '../types/audit';

interface PyWebViewWindowApi {
  minimize?: () => Promise<void>;
  toggle_maximize?: () => Promise<boolean>;
  close?: () => Promise<void>;
  pick_file?: () => Promise<string>;
  pick_folder?: () => Promise<string>;
}

declare global {
  interface Window {
    pywebview?: {
      api?: PyWebViewWindowApi;
    };
  }
}

export function isDesktopBridge(): boolean {
  return typeof window !== 'undefined' && Boolean(window.pywebview?.api);
}

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!resp.ok) {
    const msg = await resp.text();
    throw new Error(msg || `HTTP ${resp.status}`);
  }
  return (await resp.json()) as T;
}

export const desktopApi = {
  async windowMinimize(): Promise<void> {
    if (window.pywebview?.api?.minimize) {
      await window.pywebview.api.minimize();
    }
  },
  async windowToggleMaximize(): Promise<boolean> {
    if (window.pywebview?.api?.toggle_maximize) {
      return await window.pywebview.api.toggle_maximize();
    }
    return false;
  },
  async windowClose(): Promise<void> {
    if (window.pywebview?.api?.close) {
      await window.pywebview.api.close();
    }
  },
  async pickFile(): Promise<string> {
    if (window.pywebview?.api?.pick_file) {
      return (await window.pywebview.api.pick_file()) || '';
    }
    const res = await fetchJson<{ path: string }>('/api/dialog/file', { method: 'POST' });
    return res.path || '';
  },
  async pickFolder(): Promise<string> {
    if (window.pywebview?.api?.pick_folder) {
      return (await window.pywebview.api.pick_folder()) || '';
    }
    const res = await fetchJson<{ path: string }>('/api/dialog/folder', { method: 'POST' });
    return res.path || '';
  },
  async getBootstrap(): Promise<{
    rw_status: RwDatabaseStatus;
    settings: AppSettings;
    history: HistoryItem[];
    initial_path: string;
    version: string;
  }> {
    return await fetchJson('/api/bootstrap');
  },
  async saveSettings(settings: AppSettings): Promise<AppSettings> {
    return await fetchJson('/api/settings', {
      method: 'POST',
      body: JSON.stringify(settings),
    });
  },
  async startBatchAudit(payload: {
    input_path: string;
    output_dir: string;
    recursive: boolean;
    resume: boolean;
    skip_context: boolean;
    proxy: string;
    no_proxy: boolean;
    mailto: string;
    workers: number;
  }): Promise<{ job_id: string }> {
    return await fetchJson('/api/audit/start', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
  async uploadAndAudit(files: FileList, options: AppSettings): Promise<{ job_id: string; saved_path: string }> {
    const form = new FormData();
    Array.from(files).forEach((f) => form.append('files', f, f.name));
    form.append('options', JSON.stringify(options));
    const resp = await fetch('/api/audit/upload', { method: 'POST', body: form });
    if (!resp.ok) {
      throw new Error(await resp.text());
    }
    return (await resp.json()) as { job_id: string; saved_path: string };
  },
  async startSingleLookup(payload: {
    query: string;
    proxy: string;
    no_proxy: boolean;
    mailto: string;
  }): Promise<{ job_id: string }> {
    return await fetchJson('/api/lookup/start', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
  async getJobProgress(jobId: string): Promise<JobProgress> {
    return await fetchJson(`/api/jobs/${encodeURIComponent(jobId)}`);
  },
  async updateRetractionWatch(payload: { proxy: string; no_proxy: boolean }): Promise<{ job_id: string }> {
    return await fetchJson('/api/rw/update', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
  async checkDatabases(payload: { proxy: string; no_proxy: boolean }): Promise<{
    rw_status: RwDatabaseStatus;
    databases: DbConnectivityItem[];
  }> {
    return await fetchJson('/api/databases/ping', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
  async loadHistoryResult(jsonPath: string): Promise<AuditResult> {
    return await fetchJson('/api/history/load', {
      method: 'POST',
      body: JSON.stringify({ json_path: jsonPath }),
    });
  },
  async openLocalPath(path: string): Promise<void> {
    await fetchJson('/api/open-path', {
      method: 'POST',
      body: JSON.stringify({ path }),
    });
  },
};
