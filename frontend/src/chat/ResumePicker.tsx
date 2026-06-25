// Resume picker — list threads to resume / fork / archive.
// Mirrors Codex's `tui/src/resume_picker.rs`.

import React from 'react';
import { X, MessageSquare, GitBranch, Archive, Trash2 } from 'lucide-react';
import { useStore } from '../shared/store';
import type { Thread } from '../types';

interface Props {
  open: boolean;
  onClose: () => void;
}

export function ResumePicker({ open, onClose }: Props) {
  const threads = useStore(s => s.threads);
  const switchThread = useStore(s => s.switchThread);
  const archive = useStore(s => s.archiveThread);
  const fork = useStore(s => s.forkThread);
  const del = useStore(s => s.deleteThread);

  if (!open) return null;
  const visible = threads.filter(t => !t.archived);
  const archived = threads.filter(t => t.archived);

  return (
    <div className="resume-overlay" role="dialog" aria-modal="true">
      <div className="resume-modal">
        <div className="resume-header">
          <span><MessageSquare size={14} /> Resume a thread</span>
          <button onClick={onClose} title="Close"><X size={14} /></button>
        </div>
        <div className="resume-body">
          {visible.length === 0 && <div className="resume-empty">No threads yet — start one with /new.</div>}
          {visible.map(t => (
            <ThreadRow key={t.id} t={t} onPick={() => { switchThread(t.id); onClose(); }}
              onFork={async () => { await fork(t.id); onClose(); }}
              onArchive={async () => { await archive(t.id); }}
              onDelete={async () => { await del(t.id); }} />
          ))}
          {archived.length > 0 && (
            <>
              <div className="resume-section">Archived ({archived.length})</div>
              {archived.map(t => (
                <ThreadRow key={t.id} t={t} muted onPick={() => { switchThread(t.id); onClose(); }} />
              ))}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function ThreadRow({ t, onPick, onFork, onArchive, onDelete, muted }:
  { t: Thread; onPick: () => void; onFork?: () => void; onArchive?: () => void; onDelete?: () => void; muted?: boolean }) {
  return (
    <div className={`resume-row ${muted ? 'muted' : ''}`} onClick={onPick}>
      <div className="resume-row-main">
        <div className="resume-row-name">{t.name}</div>
        <div className="resume-row-meta">
          <span><GitBranch size={11} /> {t.cwd}</span>
          <span>· {t.mode}</span>
          <span>· {new Date(t.updated_at * 1000).toLocaleString()}</span>
          {t.parent_id && <span>· forked</span>}
        </div>
      </div>
      {!muted && (
        <div className="resume-row-actions" onClick={e => e.stopPropagation()}>
          {onFork && <button title="Fork" onClick={onFork}><GitBranch size={12} /></button>}
          {onArchive && <button title="Archive" onClick={onArchive}><Archive size={12} /></button>}
          {onDelete && <button title="Delete" onClick={onDelete}><Trash2 size={12} /></button>}
        </div>
      )}
    </div>
  );
}
