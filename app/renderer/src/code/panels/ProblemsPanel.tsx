// Problems panel — placeholder listing recent tool errors.

import React from 'react';
import { useStore } from '../../shared/store';

export function ProblemsPanel() {
  const errors = useStore(s => s.toolCalls.filter(tc => tc.error));
  return (
    <div className="panel-problems">
      {errors.length === 0 && <div className="muted" style={{ padding: 12 }}>No problems.</div>}
      {errors.map(e => (
        <div key={e.id} className="problem-row">
          <span className="problem-sev">Error</span>
          <code>{e.name}</code>
          <span>{e.error}</span>
        </div>
      ))}
    </div>
  );
}
