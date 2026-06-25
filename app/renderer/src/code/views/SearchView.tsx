// Search — ripgrep-style query + replace + result list.
// Mirrors VSCode's `searchView.ts`.

import React, { useState } from 'react';
import { Search, Replace, ArrowDown } from 'lucide-react';
import { api } from '../../api';
import { useStore } from '../../shared/store';

export function SearchView() {
  const [query, setQuery] = useState('');
  const [replace, setReplace] = useState('');
  const [regex, setRegex] = useState(false);
  const [hits, setHits] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const openFile = (p: string) => { useStore.getState().openFile(p); };

  const run = async () => {
    if (!query.trim()) return;
    setBusy(true);
    try {
      const out = await api.fsSearch({ query, regex, ctx: 2, max_hits: 200 });
      setHits(out.hits || []);
    } finally { setBusy(false); }
  };

  return (
    <div className="view view-search">
      <div className="view-header"><span>Search</span></div>
      <div className="view-search-row">
        <Search size={12} />
        <input placeholder="Search" value={query} onChange={e => setQuery(e.target.value)}
               onKeyDown={e => e.key === 'Enter' && run()} />
        <label title="Regex"><input type="checkbox" checked={regex} onChange={e => setRegex(e.target.checked)} />.*</label>
      </div>
      <div className="view-search-row">
        <Replace size={12} />
        <input placeholder="Replace" value={replace} onChange={e => setReplace(e.target.value)} />
      </div>
      <button onClick={run} disabled={busy}>{busy ? 'Searching…' : `Search (${hits.length})`}</button>
      <div className="view-body">
        {hits.map((h, i) => (
          <div key={i} className="search-hit" onClick={() => openFile(h.path)}>
            <div className="search-hit-path">{h.path}:{h.line}:{h.column}</div>
            <div className="search-hit-snippet">{h.snippet}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
