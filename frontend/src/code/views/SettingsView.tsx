// Settings view — JSON-tree editor for workspace settings (placeholder).
// In VSCode this is a complex tree; here we ship a basic JSON editor + a few
// common toggles that write back to localStorage.

import React, { useState } from 'react';
import { useStore } from '../../shared/store';

export function SettingsView() {
  const theme = useStore(s => s.theme);
  const setTheme = useStore(s => s.setTheme);
  const policy = useStore(s => s.approvalPolicy);
  const setPolicy = useStore(s => s.setApprovalPolicy);

  return (
    <div className="view view-settings">
      <div className="view-header"><span>Settings</span></div>
      <div className="settings-group">
        <h4>Appearance</h4>
        <label>Theme:&nbsp;
          <select value={theme} onChange={e => setTheme(e.target.value as any)}>
            <option value="dark">Dark</option>
            <option value="light">Light</option>
          </select>
        </label>
      </div>
      <div className="settings-group">
        <h4>Agent</h4>
        <label>Approval policy:&nbsp;
          <select value={policy} onChange={e => setPolicy(e.target.value as any)}>
            <option value="untrusted">Untrusted (always ask)</option>
            <option value="on-request">On request (ask for exec/patch)</option>
            <option value="on-failure">On failure (only when tool errors)</option>
            <option value="never">Never</option>
          </select>
        </label>
      </div>
      <div className="muted" style={{ padding: 12, fontSize: 11 }}>
        Settings are stored in localStorage. Workspace trust is configured via
        <code> OMNI_AGENT_ROOT </code> in <code>.env</code>.
      </div>
    </div>
  );
}
