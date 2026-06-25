// Chat header — thread name + mode + branch + actions (model picker, resume).

import React from 'react';
import { useStore } from '../shared/store';
import { History, Settings2 } from 'lucide-react';

interface Props {
  onOpenResume: () => void;
}

export function ChatHeader({ onOpenResume }: Props) {
  const thread = useStore(s => s.threads.find(t => t.id === s.activeThreadId));
  const mode = useStore(s => s.mode);
  const modes = useStore(s => s.modes);
  const setMode = useStore(s => s.setMode);
  const rename = useStore(s => s.renameThread);

  return (
    <div className="chat-header">
      <button className="chat-header-resume" onClick={onOpenResume} title="Resume / fork / archive">
        <History size={14} /> {thread?.name || 'New thread'}
      </button>
      <select
        value={mode}
        onChange={e => setMode(e.target.value as any)}
        title="Collaboration mode"
        className={`mode-select mode-${mode}`}
      >
        {modes.map(m => <option key={m.key} value={m.key}>{m.label}</option>)}
      </select>
      <div className="spacer" />
      <button className="ghost" title="Rename thread" onClick={() => {
        const next = prompt('Rename thread:', thread?.name || '');
        if (next && thread) rename(thread.id, next);
      }}>
        <Settings2 size={14} />
      </button>
    </div>
  );
}
