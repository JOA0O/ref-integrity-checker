import { useMemo, useState } from 'react';
import type { AuditRow, RiskFilter, RiskStatus, SortDir, SortField } from '../types/audit';

const STATUS_SEVERITY: Record<RiskStatus, number> = {
  RETRACTED: 1,
  SUSPICIOUS_FABRICATED: 2,
  EXPRESSION_OF_CONCERN: 3,
  SUSPICIOUS_MISMATCH: 4,
  VERIFIED: 5,
};

export function useTableFilterSort(rows: readonly AuditRow[]) {
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<RiskFilter>('ALL');
  const [sortField, setSortField] = useState<SortField>('ref_num');
  const [sortDir, setSortDir] = useState<SortDir>('asc');

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDir((prev) => (prev === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortField(field);
      setSortDir('asc');
    }
  };

  const filteredRows = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const list = rows.filter((r) => {
      if (statusFilter !== 'ALL' && r.status !== statusFilter) {
        return false;
      }
      if (!q) return true;
      return (
        r.parsed_title.toLowerCase().includes(q) ||
        r.best_title.toLowerCase().includes(q) ||
        r.parsed_authors.toLowerCase().includes(q) ||
        r.best_doi.toLowerCase().includes(q) ||
        r.parsed_doi.toLowerCase().includes(q) ||
        r.parsed_journal.toLowerCase().includes(q) ||
        r.raw.toLowerCase().includes(q)
      );
    });

    const mult = sortDir === 'asc' ? 1 : -1;
    return [...list].sort((a, b) => {
      switch (sortField) {
        case 'ref_num':
          return (a.ref_num - b.ref_num) * mult;
        case 'title':
          return (a.parsed_title || a.raw).localeCompare(b.parsed_title || b.raw) * mult;
        case 'doi':
          return (a.best_doi || a.parsed_doi).localeCompare(b.best_doi || b.parsed_doi) * mult;
        case 'year':
          return (a.parsed_year || a.best_year).localeCompare(b.parsed_year || b.best_year) * mult;
        case 'source':
          return a.best_source.localeCompare(b.best_source) * mult;
        case 'status':
          return (STATUS_SEVERITY[a.status] - STATUS_SEVERITY[b.status]) * mult;
        default:
          return 0;
      }
    });
  }, [rows, searchQuery, statusFilter, sortField, sortDir]);

  const counts = useMemo(() => {
    const map: Record<RiskFilter, number> = {
      ALL: rows.length,
      VERIFIED: 0,
      RETRACTED: 0,
      EXPRESSION_OF_CONCERN: 0,
      SUSPICIOUS_FABRICATED: 0,
      SUSPICIOUS_MISMATCH: 0,
    };
    for (const r of rows) {
      map[r.status] = (map[r.status] || 0) + 1;
    }
    return map;
  }, [rows]);

  return {
    searchQuery,
    setSearchQuery,
    statusFilter,
    setStatusFilter,
    sortField,
    sortDir,
    handleSort,
    filteredRows,
    counts,
  } as const;
}
