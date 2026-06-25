// Title bar — current branch + project name + menu actions.

import React from 'react';
import { useStore } from '../shared/store';
import { Search, Settings, MessageSquare } from 'lucide-react';

export function TitleBar() {
  const root = useStore(s => s.trustedRoot);
  const thread = useStore(s => s.threads.find(t => t.id === s.activeThreadId));
  const setView = useStore(s => s.setSidebarView);
  const toggleAux = useStore(s => s.toggleAuxiliary);

  return (
    <div className="titlebar">
      <span className="titlebar-brand">⚡ OMNI</span>
      <span className="titlebar-sep" />
      <button className="titlebar-item" onClick={() => alert('File menu placeholder\nOpen workspace = set OMNI_AGENT_ROOT in .env')}>File</button>
      <button className="titlebar-item" onClick={() => alert('Edit menu placeholder')}>Edit</button>
      <button className="titlebar-item" onClick={() => alert('View menu placeholder')}>View</button>
      <button className="titlebar-item" onClick={() => alert('Run menu placeholder')}>Run</button>
      <button className="titlebar-item" onClick={() => alert('Help menu placeholder')}>Help</button>
      <span className="titlebar-sep" />
      <span className="titlebar-cwd" title={root}>{root.split(/[\\/]/).slice(-2).join('/') || root}</span>
      <span className="spacer" />
      <button className="titlebar-icon" title="Command Palette (Ctrl+Shift+P)"
              onClick={() => alert('Press Ctrl+Shift+P to open the command palette')}>
        <Search size={14} />
      </button>
      <button className="titlebar-icon" title="Toggle Auxiliary (Chat) bar" onClick={toggleAux}>
        <MessageSquare size={14} />
      </button>
      <button className="titlebar-icon" title="Settings" onClick={() => setView('settings')}>
        <Settings size={14} />
      </button>
    </div>
  );
}
