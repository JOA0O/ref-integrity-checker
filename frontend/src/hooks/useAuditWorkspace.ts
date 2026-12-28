import { useCallback, useEffect, useRef, useState } from 'react';
import {
  DEFAULT_SETTINGS,
  DEMO_AUDIT_RESULT,
  INITIAL_DB_STATUSES,
  INITIAL_HISTORY,
  INITIAL_RW_STATUS,
} from '../data/mockData';
import { desktopApi } from '../services/api';
import type {
  AppSettings,
  AuditResult,
  DbConnectivityItem,
  HistoryItem,
  RwDatabaseStatus,
} from '../types/audit';

export function useAuditWorkspace() {
  const [backendConnected, setBackendConnected] = useState(false);
  const [isDemoData, setIsDemoData] = useState(true);
  const [inputPath, setInputPath] = useState('');
  const [doiQuery, setDoiQuery] = useState('');
  const [settings, setSettings] = useState<AppSettings>(DEFAULT_SETTINGS);
  const [rwStatus, setRwStatus] = useState<RwDatabaseStatus>(INITIAL_RW_STATUS);
  const [databases, setDatabases] = useState<readonly DbConnectivityItem[]>(INITIAL_DB_STATUSES);
  const [history, setHistory] = useState<readonly HistoryItem[]>(INITIAL_HISTORY);
  const [auditResult, setAuditResult] = useState<AuditResult>(DEMO_AUDIT_RESULT);
  const [selectedOccId, setSelectedOccId] = useState<string>(DEMO_AUDIT_RESULT.rows[2]?.occ_id || '');

  const [isRunning, setIsRunning] = useState(false);
  const [isUpdatingRw, setIsUpdatingRw] = useState(false);
  const [isPingingDb, setIsPingingDb] = useState(false);
  const [stageText, setStageText] = useState('Ready');
  const [logs, setLogs] = useState<readonly string[]>([
    '[UI] Loaded anonymized public demo sample (RefIntegrity-Public-Bench-26).',
  ]);
  const [logOpen, setLogOpen] = useState(false);
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  const pollTimerRef = useRef<number | null>(null);

  const showToast = useCallback((msg: string) => {
    setToastMsg(msg);
    window.setTimeout(() => {
      setToastMsg((cur) => (cur === msg ? null : cur));
    }, 3600);
  }, []);

  const refreshBootstrap = useCallback(async () => {
    try {
      const data = await desktopApi.getBootstrap();
      setBackendConnected(true);
      setRwStatus(data.rw_status);
      setSettings(data.settings);
      setHistory(data.history);
      if (data.initial_path) {
        setInputPath(data.initial_path);
      }
      setLogs((prev) => [
        ...prev,
        `[Backend] Connected to Python refcheck engine v${data.version} (RW records: ${data.rw_status.record_count.toLocaleString()}).`,
      ]);
    } catch {
      setBackendConnected(false);
    }
  }, []);

  useEffect(() => {
    void refreshBootstrap();
    return () => {
      if (pollTimerRef.current !== null) {
        window.clearInterval(pollTimerRef.current);
      }
    };
  }, [refreshBootstrap]);

  const stopPolling = useCallback(() => {
    if (pollTimerRef.current !== null) {
      window.clearInterval(pollTimerRef.current);
      pollTimerRef.current = null;
    }
  }, []);

  const pollJob = useCallback(
    (jobId: string, onDone: (result?: AuditResult) => void) => {
      stopPolling();
      pollTimerRef.current = window.setInterval(async () => {
        try {
          const prog = await desktopApi.getJobProgress(jobId);
          setStageText(prog.stage);
          if (prog.logs.length > 0) {
            setLogs(prog.logs);
          }
          if (prog.state === 'done') {
            stopPolling();
            setIsRunning(false);
            setIsUpdatingRw(false);
            onDone(prog.result);
          } else if (prog.state === 'error') {
            stopPolling();
            setIsRunning(false);
            setIsUpdatingRw(false);
            showToast(`Error: ${prog.error || 'Task failed'}`);
          }
        } catch (err) {
          stopPolling();
          setIsRunning(false);
          setIsUpdatingRw(false);
          showToast(String(err));
        }
      }, 450);
    },
    [stopPolling, showToast],
  );

  const selectResult = useCallback((res: AuditResult, demo = false) => {
    setAuditResult(res);
    setIsDemoData(demo);
    const firstRisk = res.rows.find((r) => r.status !== 'VERIFIED') || res.rows[0];
    setSelectedOccId(firstRisk ? firstRisk.occ_id : '');
  }, []);

  const handlePickFile = useCallback(async () => {
    try {
      const p = await desktopApi.pickFile();
      if (p) setInputPath(p);
    } catch (e) {
      showToast(String(e));
    }
  }, [showToast]);

  const handlePickFolder = useCallback(async () => {
    try {
      const p = await desktopApi.pickFolder();
      if (p) setInputPath(p);
    } catch (e) {
      showToast(String(e));
    }
  }, [showToast]);

  const handlePickDefaultOutputDir = useCallback(async () => {
    try {
      const p = await desktopApi.pickFolder();
      if (p) {
        setSettings((prev) => ({ ...prev, default_output_dir: p }));
      }
    } catch (e) {
      showToast(String(e));
    }
  }, [showToast]);

  const handleRunBatchAudit = useCallback(async () => {
    if (isRunning) return;
    if (!backendConnected) {
      showToast('Backend API not connected (preview mode). Launch via desktop_app.py or EXE.');
      return;
    }
    if (!inputPath.trim() && doiQuery.trim()) {
      await handleRunSingleLookup(doiQuery.trim());
      return;
    }
    if (!inputPath.trim()) {
      showToast('Please select a file/folder or enter a DOI first.');
      return;
    }
    setIsRunning(true);
    setLogOpen(true);
    setStageText('Initializing 4-DB Pipeline...');
    try {
      const { job_id } = await desktopApi.startBatchAudit({
        input_path: inputPath.trim(),
        output_dir: settings.default_output_dir.trim(),
        recursive: settings.recursive,
        resume: settings.resume,
        skip_context: settings.skip_context,
        proxy: settings.proxy.trim(),
        no_proxy: settings.no_proxy,
        mailto: settings.mailto.trim(),
        workers: settings.workers,
      });
      pollJob(job_id, (res) => {
        if (res) {
          selectResult(res, false);
          showToast(`Audit complete: ${res.summary.total_refs} references verified.`);
        }
        void refreshBootstrap();
      });
    } catch (e) {
      setIsRunning(false);
      showToast(String(e));
    }
  }, [backendConnected, doiQuery, inputPath, isRunning, pollJob, refreshBootstrap, selectResult, settings, showToast]);

  const handleDropFiles = useCallback(
    async (files: FileList) => {
      if (isRunning || !files.length) return;
      if (!backendConnected) {
        showToast('Drag-and-drop import requires the Python desktop backend.');
        return;
      }
      setIsRunning(true);
      setLogOpen(true);
      setStageText('Importing dropped file(s)...');
      try {
        const { job_id, saved_path } = await desktopApi.uploadAndAudit(files, settings);
        setInputPath(saved_path);
        pollJob(job_id, (res) => {
          if (res) {
            selectResult(res, false);
            showToast(`Audit complete: ${res.summary.total_refs} references verified.`);
          }
          void refreshBootstrap();
        });
      } catch (e) {
        setIsRunning(false);
        showToast(String(e));
      }
    },
    [backendConnected, isRunning, pollJob, refreshBootstrap, selectResult, settings, showToast],
  );

  const handleRunSingleLookup = useCallback(
    async (queryText: string) => {
      const q = queryText.trim();
      if (!q || isRunning) return;
      if (!backendConnected) {
        showToast('Live single lookup requires the Python desktop backend.');
        return;
      }
      setIsRunning(true);
      setLogOpen(true);
      setStageText('Running 4-DB single lookup...');
      try {
        const { job_id } = await desktopApi.startSingleLookup({
          query: q,
          proxy: settings.proxy.trim(),
          no_proxy: settings.no_proxy,
          mailto: settings.mailto.trim(),
        });
        pollJob(job_id, (res) => {
          if (res) {
            selectResult(res, false);
            showToast('Single 4-DB verification completed.');
          }
          void refreshBootstrap();
        });
      } catch (e) {
        setIsRunning(false);
        showToast(String(e));
      }
    },
    [backendConnected, isRunning, pollJob, refreshBootstrap, selectResult, settings, showToast],
  );

  const handleUpdateRwDb = useCallback(async () => {
    if (isUpdatingRw || isRunning) return;
    if (!backendConnected) {
      showToast('Retraction Watch update requires the Python desktop backend.');
      return;
    }
    setIsUpdatingRw(true);
    setLogOpen(true);
    setStageText('Downloading latest Retraction Watch CSV...');
    try {
      const { job_id } = await desktopApi.updateRetractionWatch({
        proxy: settings.proxy.trim(),
        no_proxy: settings.no_proxy,
      });
      pollJob(job_id, () => {
        showToast('Retraction Watch database updated.');
        void refreshBootstrap();
      });
    } catch (e) {
      setIsUpdatingRw(false);
      showToast(String(e));
    }
  }, [backendConnected, isRunning, isUpdatingRw, pollJob, refreshBootstrap, settings, showToast]);

  const handlePingDatabases = useCallback(async () => {
    if (isPingingDb || !backendConnected) return;
    setIsPingingDb(true);
    setDatabases((prev) => prev.map((d) => ({ ...d, status: 'checking' })));
    try {
      const res = await desktopApi.checkDatabases({
        proxy: settings.proxy.trim(),
        no_proxy: settings.no_proxy,
      });
      setRwStatus(res.rw_status);
      setDatabases(res.databases);
      showToast('Database connectivity check completed.');
    } catch (e) {
      showToast(String(e));
    } finally {
      setIsPingingDb(false);
    }
  }, [backendConnected, isPingingDb, settings, showToast]);

  const handleSaveSettings = useCallback(
    async (next: AppSettings) => {
      setSettings(next);
      if (backendConnected) {
        try {
          const saved = await desktopApi.saveSettings(next);
          setSettings(saved);
        } catch (e) {
          showToast(String(e));
          return;
        }
      }
      showToast('Settings saved.');
    },
    [backendConnected, showToast],
  );

  const handleLoadHistoryItem = useCallback(
    async (item: HistoryItem): Promise<boolean> => {
      try {
        const res = await desktopApi.loadHistoryResult(item.deliverables.json_path);
        selectResult({ ...res, deliverables: item.deliverables }, false);
        showToast(`Loaded audit: ${item.input_label}`);
        return true;
      } catch (e) {
        showToast(String(e));
        return false;
      }
    },
    [selectResult, showToast],
  );

  const handleOpenPath = useCallback(
    async (p?: string) => {
      if (!p) {
        showToast('No deliverable generated yet. Run a live audit first.');
        return;
      }
      try {
        await desktopApi.openLocalPath(p);
      } catch (e) {
        showToast(String(e));
      }
    },
    [showToast],
  );

  const selectedRow =
    auditResult.rows.find((r) => r.occ_id === selectedOccId) || auditResult.rows[0] || null;

  return {
    backendConnected,
    isDemoData,
    inputPath,
    setInputPath,
    doiQuery,
    setDoiQuery,
    settings,
    setSettings,
    rwStatus,
    databases,
    history,
    auditResult,
    selectedRow,
    selectedOccId,
    setSelectedOccId,
    isRunning,
    isUpdatingRw,
    isPingingDb,
    stageText,
    logs,
    clearLogs: () => setLogs([]),
    logOpen,
    setLogOpen,
    toastMsg,
    handlePickFile,
    handlePickFolder,
    handlePickDefaultOutputDir,
    handleRunBatchAudit,
    handleDropFiles,
    handleRunSingleLookup,
    handleUpdateRwDb,
    handlePingDatabases,
    handleSaveSettings,
    handleLoadHistoryItem,
    handleOpenPath,
  } as const;
}
