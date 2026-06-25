// Footer status bar for the Chat tab (Codex-style).
// Shows cwd · branch · mode · provider · tokens · memory · pending approvals.

import React from 'react';
import { useStore } from '../shared/store';

export function ChatFooter() {
  const thread = useStore(s => s.threads.find(t => t.id === s.activeThreadId));
  const mode = useStore(s => s.mode);
  const pending = useStore(s => s.pendingApprovals.length);
  const exes = useStore(s => s.runningExecs.length);
  const root = useStore(s => s.trustedRoot);
  const last = useStore(s => {
    const xs = s.messages.filter(m => m.role === 'assistant' && m.tokens_in);
    return xs[xs.length - 1];
  });

  return (
    <div className="chat-footer">
      <span title="Trusted workspace root">{shortPath(root)}</span>
      <span>·</span>
      <span>{thread?.name || 'no thread'}</span>
      <span>·</span>
      <span className={`mode-pill mode-${mode}`}>{mode}</span>
      <span className="spacer" />
      {last?.provider && <span>via {last.provider}</span>}
      {last?.tokens_in != null && <span>· in={last.tokens_in} out={last.tokens_out ?? 0}</span>}
      {exes > 0 && <span className="warn">· {exes} exec running</span>}
      {pending > 0 && <span className="warn">· {pending} approval{pending > 1 ? 's' : ''}</span>}
    </div>
  );
}

function shortPath(p: string): string {
  if (!p) return '';
  const parts = p.replace(/\\/g, '/').split('/');
  if (parts.length <= 3) return p;
  return '…/' + parts.slice(-2).join('/');
}
