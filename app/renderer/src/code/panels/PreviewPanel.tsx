// Live preview panel for the Workbench bottom area.
//
// Reads the active editor tab and renders HTML/CSS/JS/TSX content in an iframe.
// Falls back to a simple playground editor when no previewable file is open.
// Supports Vanilla / React / Vue templates in playground mode.

import React, { useEffect, useRef, useState, useCallback } from 'react';
import Editor from '@monaco-editor/react';
import { useStore } from '../../shared/store';
import { api } from '../../api';

const TEMPLATES: Record<string, { html: string; css: string; js: string }> = {
  vanilla: {
    html: '<h1>Hello OMNI</h1>\n<button id="btn">Click me</button>',
    css: 'body { font-family: sans-serif; padding: 24px; } h1 { color: #58a6ff; }',
    js: "document.getElementById('btn').onclick = () => alert('hi!');",
  },
  react: {
    html: '<div id="root"></div>',
    css: 'body { font-family: sans-serif; padding: 24px; }',
    js: "const App = () => <h1 style={{color:'#58a6ff'}}>Hello React</h1>;\nReactDOM.createRoot(document.getElementById('root')).render(<App/>);",
  },
  vue: {
    html: '<div id="app">{{ msg }}</div>',
    css: 'body { font-family: sans-serif; padding: 24px; }',
    js: "Vue.createApp({ data: () => ({ msg: 'Hello Vue' }) }).mount('#app');",
  },
};

type Mode = 'preview' | 'playground';

export function PreviewPanel() {
  const activeTab = useStore(s => s.openTabs.find(t => t.id === s.activeTabId));
  const updateTab = useStore(s => s.updateTabContent);
  const execEvents = useStore(s => s.execEvents);

  const [mode, setMode] = useState<Mode>('preview');
  const [tpl, setTpl] = useState<keyof typeof TEMPLATES>('vanilla');
  const [html, setHtml] = useState(TEMPLATES.vanilla.html);
  const [css, setCss] = useState(TEMPLATES.vanilla.css);
  const [js, setJs] = useState(TEMPLATES.vanilla.js);
  const [playActive, setPlayActive] = useState<'html'|'css'|'js'>('html');
  const [execOutput, setExecOutput] = useState<string | null>(null);
  const [executing, setExecuting] = useState(false);
  const iframeRef = useRef<HTMLIFrameElement | null>(null);

  // Determine if the active tab is previewable (HTML/CSS/JS/TSX)
  const isPreviewable = activeTab && ['html', 'css', 'javascript', 'typescript', 'jsx', 'tsx', 'vue', 'svg'].includes(activeTab.language);
  const lang = activeTab?.language || '';

  // Build the preview content from the active tab + related open files
  const buildPreviewFromTabs = useCallback(() => {
    if (!activeTab) return null;
    const tabs = useStore.getState().openTabs;

    const byExt = (ext: string) =>
      tabs.find(t => t.path.endsWith(ext))?.content || '';

    // Determine what we're previewing based on the active file's extension
    const ext = activeTab.path.split('.').pop()?.toLowerCase() || '';

    if (['html', 'htm'].includes(ext)) {
      // HTML file: inject linked CSS/JS from other tabs
      const cssContent = byExt('.css');
      const jsContent = byExt('.js');
      // Inject CSS into head and JS before </body>
      let doc = activeTab.content;
      if (cssContent) {
        const style = `<style>\n${cssContent}\n</style>`;
        doc = doc.replace('</head>', `${style}\n</head>`);
      }
      if (jsContent) {
        const script = `<script>try {\n${jsContent}\n} catch(e) { console.error(e); }<\/script>`;
        doc = doc.replace('</body>', `${script}\n</body>`);
      }
      return doc;
    }

    if (['js', 'jsx', 'ts', 'tsx'].includes(ext)) {
      // JS/TS file: check if companion HTML exists
      const htmlContent = byExt('.html') || '<div id="root"></div>';
      const cssContent = byExt('.css') || '';

      const hasJsx = /\.(tsx|jsx)$/.test(activeTab.path) || activeTab.content.includes('createRoot');

      if (hasJsx) {
        return `<!DOCTYPE html>
<html>
<head>
  <style>${cssContent}</style>
  <script crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
  <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
  <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
</head>
<body>
  ${htmlContent}
  <script type="text/babel" data-presets="env,react">${activeTab.content}</script>
</body>
</html>`;
      }

      return `<!DOCTYPE html>
<html>
<head>
  <style>${cssContent}</style>
</head>
<body>
  ${htmlContent}
  <script>try { ${activeTab.content} } catch(e) { console.error(e) }</script>
</body>
</html>`;
    }

    if (ext === 'css') {
      const htmlContent = byExt('.html') || '<h1>CSS Preview</h1>\n<div class="box">Styled Box</div>';
      return `<!DOCTYPE html>
<html>
<head>
  <style>${activeTab.content}</style>
</head>
<body>${htmlContent}</body>
</html>`;
    }

    if (ext === 'svg') {
      return activeTab.content;
    }

    return null;
  }, [activeTab]);

  // Debounced iframe update for preview mode
  useEffect(() => {
    if (mode !== 'preview' || !iframeRef.current) return;
    const t = setTimeout(() => {
      const doc = buildPreviewFromTabs();
      if (doc && iframeRef.current) {
        iframeRef.current.srcdoc = doc;
      }
    }, 300);
    return () => clearTimeout(t);
  }, [activeTab?.content, activeTab?.path, mode, buildPreviewFromTabs]);

  // Debounced iframe update for playground mode
  useEffect(() => {
    if (mode !== 'playground' || !iframeRef.current) return;
    const t = setTimeout(() => {
      const merged = `<!DOCTYPE html>
<html>
<head><style>${css}</style></head>
<body>
  ${html.replace(/<script[\s\S]*?<\/script>/g, '')}
  <script>try { ${js} } catch (e) { console.error(e); }</script>
</body>
</html>`;
      if (iframeRef.current) {
        iframeRef.current.srcdoc = merged;
      }
    }, 300);
    return () => clearTimeout(t);
  }, [html, css, js, mode]);

  // Watch exec events for Python run output
  const execRef = useRef<string | null>(null);
  useEffect(() => {
    if (!execRef.current) return;
    const last = execEvents[execEvents.length - 1];
    if (last && last.exec_id === execRef.current) {
      if (last.kind === 'chunk' && last.data) {
        setExecOutput(prev => (prev || '') + last.data!);
      }
      if (last.kind === 'done') {
        setExecuting(false);
        setExecOutput(prev => (prev || '') + `\n[exit: ${last.exit}]`);
        execRef.current = null;
      }
      if (last.kind === 'error') {
        setExecuting(false);
        setExecOutput(prev => (prev || '') + `\n[error: ${last.error}]`);
        execRef.current = null;
      }
    }
  }, [execEvents]);

  const runPython = async () => {
    if (!activeTab || executing) return;
    setExecuting(true);
    setExecOutput('');
    try {
      const res = await api.exec({ command: `python -c "${activeTab.content.replace(/"/g, '\\"')}"`, cwd: '/' });
      if (res.exec_id) {
        execRef.current = res.exec_id;
      } else {
        setExecOutput('Failed to get exec_id from daemon');
        setExecuting(false);
      }
    } catch (e: any) {
      setExecOutput(`Error: ${e.message}`);
      setExecuting(false);
    }
  };

  const switchTpl = (k: keyof typeof TEMPLATES) => {
    setTpl(k);
    setHtml(TEMPLATES[k].html);
    setCss(TEMPLATES[k].css);
    setJs(TEMPLATES[k].js);
  };

  const aiFix = async (code: string, language: string) => {
    try {
      const r = await api.chat([
        { role: 'system', content: 'You fix code. Output ONLY the corrected code, no prose, no fences.' },
        { role: 'user', content: `Fix this ${language}:\n\n${code}` },
      ], { task_label: 'code_generation' });
      return r.text;
    } catch (e: any) {
      alert('AI fix error: ' + e.message);
      return code;
    }
  };

  const handleAiFixPlayground = async () => {
    const code = playActive === 'html' ? html : playActive === 'css' ? css : js;
    const fixed = await aiFix(code, playActive);
    if (playActive === 'html') setHtml(fixed);
    else if (playActive === 'css') setCss(fixed);
    else setJs(fixed);
  };

  const handleAiFixEditor = async () => {
    if (!activeTab) return;
    const fixed = await aiFix(activeTab.content, activeTab.language);
    updateTab(activeTab.id, fixed);
  };

  return (
    <div className="preview-panel">
      <div className="preview-toolbar">
        <div className="preview-mode-tabs">
          <button className={mode === 'preview' ? 'active' : ''}
                  onClick={() => setMode('preview')}>
            <span>📄 Preview</span>
          </button>
          <button className={mode === 'playground' ? 'active' : ''}
                  onClick={() => setMode('playground')}>
            <span>🎮 Playground</span>
          </button>
        </div>

        <div className="preview-actions">
          {mode === 'preview' && isPreviewable && lang === 'python' && (
            <button onClick={runPython} disabled={executing}>
              {executing ? '⏳ Running...' : '▶️ Run Python'}
            </button>
          )}
          {mode === 'preview' && isPreviewable && lang !== 'python' && (
            <>
              <button onClick={handleAiFixEditor}>🤖 AI Fix</button>
              <span className="preview-hint">Auto-refreshes on edit</span>
            </>
          )}
          {mode === 'playground' && (
            <>
              {(['vanilla', 'react', 'vue'] as const).map(k => (
                <button key={k} className={tpl === k ? 'primary' : ''}
                        onClick={() => switchTpl(k)}>{k}</button>
              ))}
              <button onClick={handleAiFixPlayground}>🤖 AI Fix</button>
            </>
          )}
        </div>
      </div>

      <div className="preview-body">
        {mode === 'preview' && (
          <>
            {isPreviewable ? (
              <iframe ref={iframeRef} title="preview"
                      className="preview-iframe" />
            ) : execOutput !== null ? (
              <pre className="preview-output">{execOutput}</pre>
            ) : lang === 'python' ? (
              <div className="preview-empty">
                <p>🐍 Python file detected</p>
                <p className="muted">Click <strong>Run Python</strong> to execute</p>
              </div>
            ) : (
              <div className="preview-empty">
                <p>No previewable file open</p>
                <p className="muted">Open an HTML, CSS, JS, TSX, or Vue file to preview it here</p>
              </div>
            )}
          </>
        )}

        {mode === 'playground' && (
          <div className="playground-layout">
            <div className="playground-editor">
              <div className="playground-tabs">
                {(['html', 'css', 'js'] as const).map(a => (
                  <button key={a}
                          className={playActive === a ? 'active' : ''}
                          onClick={() => setPlayActive(a)}>
                    {a.toUpperCase()}
                  </button>
                ))}
              </div>
              <div className="playground-editor-host">
                <Editor
                  height="100%"
                  language={playActive}
                  value={playActive === 'html' ? html : playActive === 'css' ? css : js}
                  onChange={(v) => {
                    if (playActive === 'html') setHtml(v || '');
                    else if (playActive === 'css') setCss(v || '');
                    else setJs(v || '');
                  }}
                  theme="vs-dark"
                  options={{ minimap: { enabled: false }, fontSize: 12, lineNumbers: 'off' }}
                />
              </div>
            </div>
            <div className="playground-preview">
              <iframe ref={iframeRef} title="playground-preview"
                      className="preview-iframe" />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
