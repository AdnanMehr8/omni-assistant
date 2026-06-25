// Source Control — placeholder using agent exec to run git.

import React, { useEffect, useState } from 'react';
import { GitBranch, RefreshCw } from 'lucide-react';
import { useStore } from '../../shared/store';
import { api } from '../../api';

export function ScmView() {
  const root = useStore(s => s.trustedRoot);
  const [output, setOutput] = useState<string>('');
  const [busy, setBusy] = useState(false);
  const run = async (cmd: string) => {
    setBusy(true);
    try {
      const r = await api.exec({ command: cmd, cwd: root });
      setOutput((r.events || []).filter((e: any) => e.kind === 'chunk').map((e: any) => e.data).join(''));
    } catch (e: any) {
      setOutput('error: ' + e.message);
    } finally { setBusy(false); }
  };
  return (
    <div className="view view-scm">
      <div className="view-header"><span>Source Control</span>
        <button onClick={() => run('git status --short')}><RefreshCw size={12} /></button>
      </div>
      <div className="scm-actions">
        <button onClick={() => run('git status')} disabled={busy}>git status</button>
        <button onClick={() => run('git diff')} disabled={busy}>git diff</button>
        <button onClick={() => run('git log --oneline -n 20')} disabled={busy}>git log</button>
      </div>
      <div className="view-body">
        <pre style={{ whiteSpace: 'pre-wrap' }}>{output || 'Run a command above to see output.'}</pre>
      </div>
    </div>
  );
}
