// Bottom status bar — branch · language · Omni mode · cursor position · execs.

import React from 'react';
import { useStore } from '../shared/store';
import { GitBranch, Zap, Bell } from 'lucide-react';

export function StatusBar() {
  const thread = useStore(s => s.threads.find(t => t.id === s.activeThreadId));
  const mode = useStore(s => s.mode);
  const tab = useStore(s => s.openTabs.find(t => t.id === s.activeTabId));
  const pending = useStore(s => s.pendingApprovals.length);
  const exes = useStore(s => s.runningExecs.length);
  const trusted = useStore(s => s.trustedRoot);

  return (
    <div className="statusbar statusbar-workbench">
      <span title="Trusted workspace root"><GitBranch size={11} /> {trusted.split(/[\\/]/).slice(-1)[0] || trusted}</span>
      <span>· {tab?.language || 'plaintext'}</span>
      <span>· Ln 1, Col 1</span>
      <span>· UTF-8</span>
      <span>· LF</span>
      <span className="spacer" />
      <span className="statusbar-omni"><Zap size={11} /> Omni: {mode}</span>
      {exes > 0 && <span>· {exes} exec</span>}
      {pending > 0 && <span className="warn">· {pending} approval{pending > 1 ? 's' : ''} <Bell size={10} /></span>}
      <span>· OMNI v0.1</span>
    </div>
  );
}
