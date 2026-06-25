// Multi-tab editor area with Monaco. Side-by-side diff editor when a diff
// pair is set in the store.
//
// Mirrors VSCode's `editorPart.ts` + `editorGroupView.ts` + `multiEditorTabsControl.ts`
// but implemented with React state + Monaco's `DiffEditor`.

import React from 'react';
import Editor, { DiffEditor } from '@monaco-editor/react';
import { useStore } from '../shared/store';
import { X, Circle, SplitSquareHorizontal, XSquare } from 'lucide-react';
import { useEffect, useState } from 'react';
import { api } from '../api';

export function EditorArea() {
  const tabs = useStore(s => s.openTabs);
  const active = useStore(s => s.activeTabId);
  const close = useStore(s => s.closeTab);
  const setActive = useStore(s => s.setActiveTab);
  const update = useStore(s => s.updateTabContent);
  const diff = useStore(s => s.diffPair);
  const setDiff = useStore(s => s.setDiffPair);
  const [split, setSplit] = useState(false);

  // Default to first tab if none active.
  useEffect(() => {
    if (!active && tabs.length) setActive(tabs[0].id);
  }, [active, tabs, setActive]);

  const tab = tabs.find(t => t.id === active);

  if (diff) {
    return (
      <div className="editor-area">
        <DiffHeader onClose={() => setDiff(null)} />
        <div className="editor-host">
          <DiffEditor
            original={diff.left}
            modified={diff.right}
            language="plaintext"
            theme="vs-dark"
            options={{ readOnly: true, renderSideBySide: true, fontSize: 13 }}
          />
        </div>
      </div>
    );
  }

  return (
    <div className="editor-area">
      <div className="tab-strip">
        {tabs.map(t => (
          <div
            key={t.id}
            className={`tab-strip-tab ${t.id === active ? 'active' : ''}`}
            onClick={() => setActive(t.id)}
            title={t.path}
          >
            {t.dirty && <Circle size={8} fill="currentColor" />}
            <span className="tab-strip-label">{t.title}</span>
            <button className="tab-strip-close" onClick={e => { e.stopPropagation(); close(t.id); }}>
              <X size={12} />
            </button>
          </div>
        ))}
        <div className="tab-strip-spacer" />
        <button className="tab-strip-icon" title="Split editor" onClick={() => setSplit(s => !s)}>
          {split ? <XSquare size={14} /> : <SplitSquareHorizontal size={14} />}
        </button>
      </div>
      <div className="editor-host">
        {tab ? (
          <Editor
            height="100%"
            language={tab.language}
            value={tab.content}
            theme="vs-dark"
            options={{
              minimap: { enabled: true, scale: 1 },
              fontSize: 13,
              wordWrap: 'on',
              automaticLayout: true,
              scrollBeyondLastLine: false,
              renderWhitespace: 'selection',
            }}
            onChange={(v) => update(tab.id, v || '')}
          />
        ) : (
          <div className="empty">
            <p>No file open. Pick one from the Explorer (Ctrl+Shift+E).</p>
            <p className="muted">Tip: type <kbd>Ctrl+P</kbd> then a filename to open it.</p>
          </div>
        )}
      </div>
    </div>
  );
}

function DiffHeader({ onClose }: { onClose: () => void }) {
  return (
    <div className="tab-strip">
      <div className="tab-strip-tab active">
        <span className="tab-strip-label">Diff (read-only)</span>
        <button className="tab-strip-close" onClick={onClose}><X size={12} /></button>
      </div>
    </div>
  );
}
