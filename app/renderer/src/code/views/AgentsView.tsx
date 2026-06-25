// Agents view — list skills / hooks / MCP / plugins placeholders.

import React from 'react';
import { useStore } from '../../shared/store';
import { Cpu } from 'lucide-react';

export function AgentsView() {
  const skills = useStore(s => s.skills);
  const pending = useStore(s => s.pendingApprovals);
  const rules = useStore(s => s.approvalRules);
  const exes = useStore(s => s.runningExecs);

  return (
    <div className="view view-agents">
      <div className="view-header"><span>Agents</span></div>
      <div className="agents-section">
        <h4>Skills ({skills.length})</h4>
        {skills.map(s => (
          <div key={s.name} className="agents-row">
            <Cpu size={12} />
            <div>
              <div className="agents-name">/{s.name} <span className="muted">[{s.source}]</span></div>
              <div className="agents-desc">{s.description}</div>
            </div>
          </div>
        ))}
      </div>
      <div className="agents-section">
        <h4>Pending approvals ({pending.length})</h4>
        {pending.length === 0 && <div className="muted" style={{ padding: 8 }}>None.</div>}
        {pending.map(a => (
          <div key={a.id} className="agents-row warn">
            <strong>{a.kind}</strong>: <code>{JSON.stringify(a.payload).slice(0, 80)}</code>
          </div>
        ))}
      </div>
      <div className="agents-section">
        <h4>Approval rules ({rules.length})</h4>
        {rules.length === 0 && <div className="muted" style={{ padding: 8 }}>None.</div>}
        {rules.map(r => (
          <div key={r.id} className="agents-row">
            <code>{r.kind}</code> · <code>{r.pattern}</code> → <strong>{r.decision}</strong>
          </div>
        ))}
      </div>
      <div className="agents-section">
        <h4>Running execs ({exes.length})</h4>
        {exes.length === 0 && <div className="muted" style={{ padding: 8 }}>None.</div>}
        {exes.map(r => (
          <div key={r.exec_id} className="agents-row">
            pid={r.pid}: <code>{r.command}</code>
          </div>
        ))}
      </div>
    </div>
  );
}
