// Fuzzy file-search popup for @-mentions in the Chat composer.
// Mirrors Codex's `file_search_popup.rs`.

import React, { useEffect, useState } from 'react';
import { FileText } from 'lucide-react';
import type { FuzzyMatch } from '../types';
import { api } from '../api';

interface Props {
  query: string;
  selectedIndex: number;
  onSelect: (match: FuzzyMatch) => void;
  onHover: (idx: number) => void;
}

export function FileSearchPopup({ query, selectedIndex, onSelect, onHover }: Props) {
  const [matches, setMatches] = useState<FuzzyMatch[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    if (!query) { setMatches([]); return; }
    setLoading(true);
    const t = setTimeout(async () => {
      try {
        const out = await api.fsFuzzy(query, 20);
        if (!cancelled) setMatches(out.matches || []);
      } catch {
        if (!cancelled) setMatches([]);
      } finally {
        if (!cancelled) setLoading(false);
      }
    }, 80);
    return () => { cancelled = true; clearTimeout(t); };
  }, [query]);

  if (!query) return null;
  return (
    <div className="file-search-popup">
      <div className="file-search-popup-header">
        <FileText size={12} />
        <span>Files {loading ? '…' : `(${matches.length})`}</span>
      </div>
      <ul className="file-search-popup-list">
        {matches.slice(0, 8).map((m, i) => (
          <li
            key={m.path}
            className={`file-search-popup-item ${i === selectedIndex ? 'active' : ''}`}
            onMouseDown={(e) => { e.preventDefault(); onSelect(m); }}
            onMouseEnter={() => onHover(i)}
          >
            <Highlight path={m.path} indices={m.indices || []} />
          </li>
        ))}
        {matches.length === 0 && !loading && (
          <li className="file-search-popup-empty">No matches</li>
        )}
      </ul>
    </div>
  );
}

function Highlight({ path, indices }: { path: string; indices: number[] }) {
  if (!indices.length) return <span className="file-path">{path}</span>;
  const set = new Set(indices);
  const out: React.ReactNode[] = [];
  let buf = '';
  let i = 0;
  for (const ch of path) {
    if (set.has(i)) {
      if (buf) { out.push(<span key={`s${i}`}>{buf}</span>); buf = ''; }
      out.push(<span key={`m${i}`} className="file-path-hit">{ch}</span>);
    } else {
      buf += ch;
    }
    i++;
  }
  if (buf) out.push(<span key="tail">{buf}</span>);
  return <span className="file-path">{out}</span>;
}
