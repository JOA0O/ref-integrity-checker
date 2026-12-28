export type RiskStatus =
  | 'VERIFIED'
  | 'RETRACTED'
  | 'EXPRESSION_OF_CONCERN'
  | 'SUSPICIOUS_FABRICATED'
  | 'SUSPICIOUS_MISMATCH';

export type NavTab = 'batch' | 'lookup' | 'history' | 'databases' | 'settings';

export type RiskFilter =
  | 'ALL'
  | 'VERIFIED'
  | 'RETRACTED'
  | 'EXPRESSION_OF_CONCERN'
  | 'SUSPICIOUS_FABRICATED'
  | 'SUSPICIOUS_MISMATCH';

export type SortField = 'ref_num' | 'title' | 'doi' | 'year' | 'source' | 'status';
export type SortDir = 'asc' | 'desc';
export type UiLang = 'zh' | 'en';
export type ThemeMode = 'light' | 'dark';

export interface InTextContext {
  readonly page: number;
  readonly marker: string;
  readonly snippet: string;
}

export interface DbRetractionHits {
  readonly PubMed: boolean;
  readonly Crossref: boolean;
  readonly OpenAlex: boolean;
  readonly RetractionWatch: boolean;
}

export interface AuditRow {
  readonly occ_id: string;
  readonly doc_id: string;
  readonly doc_title: string;
  readonly ref_num: number;
  readonly ref_page: number;
  readonly status: RiskStatus;
  readonly verdict_cn: string;
  readonly risk_note: string;
  readonly raw: string;
  readonly parsed_authors: string;
  readonly parsed_title: string;
  readonly parsed_journal: string;
  readonly parsed_year: string;
  readonly parsed_volume: string;
  readonly parsed_pages: string;
  readonly parsed_doi: string;
  readonly best_source: string;
  readonly best_f1: number;
  readonly best_char_sim: number;
  readonly best_author_ok: boolean | null;
  readonly best_year_diff: number | null;
  readonly best_doi: string;
  readonly best_pmid: string;
  readonly best_title: string;
  readonly best_journal: string;
  readonly best_year: string;
  readonly best_authors: readonly string[];
  readonly vp_conflict: string;
  readonly db_retraction_hits: DbRetractionHits;
  readonly retraction_signals: readonly string[];
  readonly rw_nature: string;
  readonly rw_date: string;
  readonly rw_reason: string;
  readonly rw_retraction_doi: string;
  readonly in_text_contexts: readonly InTextContext[];
}

export interface AuditSummary {
  readonly total_docs: number;
  readonly total_refs: number;
  readonly VERIFIED: number;
  readonly RETRACTED: number;
  readonly EXPRESSION_OF_CONCERN: number;
  readonly SUSPICIOUS_FABRICATED: number;
  readonly SUSPICIOUS_MISMATCH: number;
  readonly elapsed_sec: number;
}

export interface AuditDocument {
  readonly doc_id: string;
  readonly title: string;
  readonly file_path: string;
  readonly ref_count: number;
  readonly missing_nums: readonly number[];
}

export interface AuditDeliverables {
  readonly out_dir: string;
  readonly xlsx_path: string;
  readonly docx_path: string;
  readonly json_path: string;
}

export interface AuditResult {
  readonly summary: AuditSummary;
  readonly documents: readonly AuditDocument[];
  readonly rows: readonly AuditRow[];
  readonly deliverables?: AuditDeliverables;
}

export interface HistoryItem {
  readonly id: string;
  readonly timestamp: string;
  readonly input_label: string;
  readonly summary: AuditSummary;
  readonly deliverables: AuditDeliverables;
}

export interface RwDatabaseStatus {
  readonly ready: boolean;
  readonly source_label: string;
  readonly file_path: string;
  readonly updated_at: string;
  readonly record_count: number;
}

export interface DbConnectivityItem {
  readonly id: 'pubmed' | 'crossref' | 'openalex' | 'retraction_watch';
  readonly name: string;
  readonly endpoint: string;
  readonly status: 'online' | 'ready' | 'offline' | 'checking';
  readonly latency_ms: number | null;
  readonly detail: string;
}

export interface AppSettings {
  readonly proxy: string;
  readonly no_proxy: boolean;
  readonly mailto: string;
  readonly workers: number;
  readonly default_output_dir: string;
  readonly recursive: boolean;
  readonly resume: boolean;
  readonly skip_context: boolean;
}

export interface JobProgress {
  readonly job_id: string;
  readonly state: 'idle' | 'running' | 'done' | 'error';
  readonly stage: string;
  readonly logs: readonly string[];
  readonly error?: string;
  readonly result?: AuditResult;
}
