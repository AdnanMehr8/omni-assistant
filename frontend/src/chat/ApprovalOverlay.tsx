// Approval overlay — modal dialog for exec / patch / MCP / permissions.
// Mirrors Codex's `bottom_pane/approval_overlay.rs`.

import React from 'react';
import { Shield, ShieldAlert, X } from 'lucide-react';
import { useStore } from '../shared/store';
import type { Approval } from '../types';

export function ApprovalOverlay() {
  const pending = useStore(s => s.pendingApprovals);
  const resolve = useStore(s => s.resolveApproval);
  const [remember, setRemember] = React.useState(false);

  if (!pending.length) return null;
  const a = pending[0];

  return (
    <div className="approval-overlay" role="dialog" aria-modal="true">
      <div className="approval-modal">
        <div className="approval-header">
          <Shield size={16} />
          <span>Approval requested</span>
          <span className="approval-kind">{a.kind}</span>
        </div>
        <div className="approval-body">
          <ApprovalSummary approval={a} />
        </div>
        <div className="approval-actions">
          <label className="approval-remember">
            <input type="checkbox" checked={remember} onChange={e => setRemember(e.target.checked)} />
            <span>Remember this rule</span>
          </label>
          <div className="approval-buttons">
            <button className="danger" onClick={() => resolve(a.id, false, remember)}>
              <X size={14} /> Deny
            </button>
            <button className="primary" onClick={() => resolve(a.id, true, remember)}>
              <Shield size={14} /> Allow
            </button>
          </div>
        </div>
        {pending.length > 1 && (
          <div className="approval-queue">
            <ShieldAlert size={12} /> {pending.length - 1} more in queue
          </div>
        )}
      </div>
    </div>
  );
}

function ApprovalSummary({ approval }: { approval: Approval }) {
  const p = approval.payload || {};
  if (approval.kind === 'exec') {
    return (
      <>
        <div className="approval-row">
          <span className="key">Command:</span>
          <code>{p.command}</code>
        </div>
        {p.cwd && (
          <div className="approval-row">
            <span className="key">CWD:</span>
            <code>{p.cwd}</code>
          </div>
        )}
      </>
    );
  }
  if (approval.kind === 'patch') {
    return (
      <>
        <div className="approval-row"><span className="key">Path:</span><code>{p.path}</code></div>
        {p.unified_diff && (
          <pre className="approval-diff">{p.unified_diff.split('\n').slice(0, 30).join('\n')}</pre>
        )}
      </>
    );
  }
  if (approval.kind === 'mcp') {
    return (
      <div className="approval-row">
        <span className="key">MCP tool:</span>
        <code>{p.tool || p.server}</code>
      </div>
    );
  }
  return (
    <pre className="approval-payload">{JSON.stringify(p, null, 2)}</pre>
  );
}
