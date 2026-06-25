// Run & Debug view — placeholder.

import React from 'react';
import { Bug } from 'lucide-react';

export function DebugView() {
  return (
    <div className="view view-debug">
      <div className="view-header"><span>Run &amp; Debug</span></div>
      <div className="muted" style={{ padding: 12 }}>
        Debugger is a placeholder. Wire to a DAP-compatible adapter to enable
        breakpoints, step-through, and the call stack.
      </div>
    </div>
  );
}
