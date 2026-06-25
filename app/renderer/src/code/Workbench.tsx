// VSCode-style workbench shell.
//
// Layout (matches `vscode-main/src/vs/workbench/browser/layout.ts`):
//
//   ┌─────────────────────────────────────────────────────────────────┐
//   │                       TitleBar (menu + path)                     │
//   ├─────┬───────────────────────────────┬───────────────────────────┤
//   │ Act │                               │                           │
//   │ Bar │         Sidebar (views)        │                           │
//   │     │                               │     Editor Area           │
//   │     ├───────────────────────────────┤     (multi-tab            │
//   │     │                               │      Monaco)               │
//   │     │       EditorArea              │                           │
//   │     │                               │                           │
//   ├─────┴───────────────────────────────┴───────────────────────────┤
//   │                       Panel (terminal/output)                   │
//   ├─────────────────────────────────────────────────────────────────┤
//   │                       StatusBar                                 │
//   └─────────────────────────────────────────────────────────────────┘
//
// Implementation note: we don't pull in `src/vs/workbench/browser/layout.ts`
// (1M+ lines of TS) — we replicate the layout *patterns* with React +
// react-resizable-panels + Monaco + xterm.js.

import React, { useEffect } from 'react';
import { PanelGroup, Panel, PanelResizeHandle } from 'react-resizable-panels';
import { TitleBar } from './TitleBar';
import { ActivityBar } from './ActivityBar';
import { Sidebar } from './Sidebar';
import { EditorArea } from './EditorArea';
import { PanelArea } from './PanelArea';
import { StatusBar } from './StatusBar';
import { AuxiliaryBar } from './AuxiliaryBar';
import { useStore } from '../shared/store';

export function Workbench() {
  const loadInitial = useStore(s => s.loadInitial);
  const sidebarVisible = useStore(s => s.sidebarVisible);
  const auxiliaryVisible = useStore(s => s.auxiliaryVisible);
  const panelVisible = useStore(s => s.panelVisible);

  useEffect(() => { loadInitial(); }, [loadInitial]);

  return (
    <div className="workbench">
      <TitleBar />
      <div className="workbench-main">
        <ActivityBar />
        <PanelGroup direction="horizontal" autoSaveId="omni-wb-h">
          {sidebarVisible && (
            <>
              <Panel defaultSize={18} minSize={12} maxSize={40}>
                <Sidebar />
              </Panel>
              <PanelResizeHandle className="resize-handle vertical" />
            </>
          )}
          <Panel defaultSize={auxiliaryVisible ? 60 : 82} minSize={30}>
            <PanelGroup direction="vertical" autoSaveId="omni-wb-v">
              <Panel defaultSize={panelVisible ? 70 : 100} minSize={20}>
                <EditorArea />
              </Panel>
              {panelVisible && (
                <>
                  <PanelResizeHandle className="resize-handle horizontal" />
                  <Panel defaultSize={30} minSize={10} maxSize={70}>
                    <PanelArea />
                  </Panel>
                </>
              )}
            </PanelGroup>
          </Panel>
          {auxiliaryVisible && (
            <>
              <PanelResizeHandle className="resize-handle vertical" />
              <Panel defaultSize={22} minSize={15} maxSize={40}>
                <AuxiliaryBar />
              </Panel>
            </>
          )}
        </PanelGroup>
      </div>
      <StatusBar />
    </div>
  );
}
