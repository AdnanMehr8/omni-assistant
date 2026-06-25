// Explorer — file tree (gitignore-aware via daemon).
// Mirrors VSCode's `explorerView.ts`.

import React, { useEffect, useState } from 'react';
import { ChevronRight, ChevronDown, File, Folder, FolderOpen, RefreshCw } from 'lucide-react';
import { useStore } from '../../shared/store';
import { api } from '../../api';
import type { FileEntry } from '../../types';

export function ExplorerView() {
  const tree = useStore(s => s.fileTree);
  const refresh = useStore(s => s.refreshFileTree);
  const openFile = useStore(s => s.openFile);
  const [filter, setFilter] = useState('');

  return (
    <div className="view view-explorer">
      <div className="view-header">
        <span>Explorer</span>
        <button title="Refresh" onClick={() => refresh()}><RefreshCw size={12} /></button>
      </div>
      <input
        className="view-filter"
        placeholder="Filter files…"
        value={filter}
        onChange={e => setFilter(e.target.value)}
      />
      <div className="view-body">
        {tree ? (
          <TreeNode entry={tree} depth={0} filter={filter} onOpen={openFile} />
        ) : (
          <div className="muted" style={{ padding: 12 }}>No workspace open.</div>
        )}
      </div>
    </div>
  );
}

function TreeNode({ entry, depth, filter, onOpen }: {
  entry: FileEntry;
  depth: number;
  filter: string;
  onOpen: (path: string) => void;
}) {
  const [open, setOpen] = useState(depth < 2);
  const isDir = entry.kind === 'directory';

  // Apply the filter: hide non-matching names unless a child matches.
  if (filter && !isDir) {
    if (!entry.path.toLowerCase().includes(filter.toLowerCase())) return null;
  }

  if (!isDir) {
    return (
      <div className="tree-row file" style={{ paddingLeft: 8 + depth * 12 }}
           onClick={() => onOpen(entry.path)}>
        <File size={12} className="tree-icon" />
        <span className="tree-label" title={entry.path}>{entry.path.split('/').pop()}</span>
      </div>
    );
  }

  return (
    <>
      <div className={`tree-row dir ${open ? 'open' : ''}`}
           style={{ paddingLeft: 4 + depth * 12 }}
           onClick={() => setOpen(o => !o)}>
        {open ? <ChevronDown size={12} className="tree-icon" /> : <ChevronRight size={12} className="tree-icon" />}
        {open ? <FolderOpen size={12} className="tree-icon" /> : <Folder size={12} className="tree-icon" />}
        <span className="tree-label">{entry.path.split('/').pop() || '/'}</span>
      </div>
      {open && entry.children?.map(c => (
        <TreeNode key={c.path} entry={c} depth={depth + 1} filter={filter} onOpen={onOpen} />
      ))}
    </>
  );
}
