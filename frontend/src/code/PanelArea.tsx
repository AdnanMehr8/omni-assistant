// Bottom panel — tabs for Terminal / Output / Problems.
// Mirrors VSCode's `panel/panelPart.ts` and `terminal.contribution.ts`.

import React, { useState } from 'react';
import { Terminal as TermIcon, ListTree, AlertTriangle } from 'lucide-react';
import { useStore } from '../shared/store';
import { IntegratedTerminal } from './terminal/IntegratedTerminal';
import { ProblemsPanel } from './panels/ProblemsPanel';
import { OutputPanel } from './panels/OutputPanel';

export function PanelArea() {
  const activeTab = useStore(s => s.activePanelTab);
  const setActive = useStore(s => s.setActivePanelTab);

  return (
    <div className="panel-area">
      <div className="panel-tabs">
        <button className={`panel-tab ${activeTab === 'terminal' ? 'active' : ''}`}
                onClick={() => setActive('terminal')}><TermIcon size={12} /> Terminal</button>
        <button className={`panel-tab ${activeTab === 'output' ? 'active' : ''}`}
                onClick={() => setActive('output')}><ListTree size={12} /> Output</button>
        <button className={`panel-tab ${activeTab === 'problems' ? 'active' : ''}`}
                onClick={() => setActive('problems')}><AlertTriangle size={12} /> Problems</button>
      </div>
      <div className="panel-host">
        {activeTab === 'terminal' && <IntegratedTerminal />}
        {activeTab === 'output' && <OutputPanel />}
        {activeTab === 'problems' && <ProblemsPanel />}
      </div>
    </div>
  );
}
