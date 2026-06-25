import { useEffect, useRef, useState } from 'react';
import Editor from '@monaco-editor/react';
import { api } from '../api';

const TEMPLATES: Record<string, { html: string; css: string; js: string }> = {
  vanilla: {
    html: '<!doctype html>\n<html><body>\n  <h1>Hello OMNI</h1>\n  <button id="b">Click</button>\n</body></html>',
    css: 'body { font-family: sans-serif; padding: 24px; } h1 { color: #58a6ff; }',
    js: "document.getElementById('b').onclick = () => alert('hi!');",
  },
  react: {
    html: '<!doctype html>\n<html><body>\n  <div id="root"></div>\n  <script crossorigin src="https://unpkg.com/react@18/umd/react.production.min.js"></script>\n  <script crossorigin src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>\n  <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>\n  <script type="text/babel" src="data:text/babel;base64,"></script>\n</body></html>',
    css: 'body { font-family: sans-serif; padding: 24px; }',
    js: "const App = () => <h1 style={{color:'#58a6ff'}}>Hello React</h1>;\nReactDOM.createRoot(document.getElementById('root')).render(<App/>);",
  },
  vue: {
    html: '<!doctype html>\n<html><body>\n  <div id="app">{{ msg }}</div>\n  <script src="https://unpkg.com/vue@3/dist/vue.global.prod.js"></script>\n</body></html>',
    css: 'body { font-family: sans-serif; padding: 24px; }',
    js: "Vue.createApp({ data: () => ({ msg: 'Hello Vue' }) }).mount('#app');",
  },
};

export default function CodeEditor() {
  const [tpl, setTpl] = useState<keyof typeof TEMPLATES>('vanilla');
  const [html, setHtml] = useState(TEMPLATES.vanilla.html);
  const [css, setCss]   = useState(TEMPLATES.vanilla.css);
  const [js, setJs]     = useState(TEMPLATES.vanilla.js);
  const [active, setActive] = useState<'html'|'css'|'js'>('html');
  const iframeRef = useRef<HTMLIFrameElement | null>(null);

  // Debounced preview update.
  useEffect(() => {
    const t = setTimeout(() => {
      const doc = TEMPLATES[tpl];
      // Use current values, not stale template defaults.
      const merged = `
        <html>
          <head><style>${css}</style></head>
          <body>${html.replace(/<script[\s\S]*?<\/script>/g, '')}
            <script>try { ${js} } catch (e) { console.error(e); }<\/script>
          </body>
        </html>`;
      if (iframeRef.current) {
        iframeRef.current.srcdoc = merged;
      }
    }, 300);
    return () => clearTimeout(t);
  }, [html, css, js, tpl]);

  // React template needs babel-standalone to compile JSX in-browser.
  useEffect(() => {
    if (tpl !== 'react') return;
    if (!iframeRef.current) return;
    const src = `
      <html><head><style>${css}</style></head><body>
        <div id="root"></div>
        <script src="https://unpkg.com/react@18/umd/react.production.min.js"></script>
        <script src="https://unpkg.com/react-dom@18/umd/react-dom.production.min.js"></script>
        <script src="https://unpkg.com/@babel/standalone/babel.min.js"></script>
        <script type="text/babel" data-presets="env,react">
          ${js}
        </script>
      </body></html>`;
    iframeRef.current.srcdoc = src;
  }, [tpl, js, css]);

  const switchTpl = (k: keyof typeof TEMPLATES) => {
    setTpl(k);
    setHtml(TEMPLATES[k].html);
    setCss(TEMPLATES[k].css);
    setJs(TEMPLATES[k].js);
  };

  const aiFix = async () => {
    const code = active === 'html' ? html : active === 'css' ? css : js;
    try {
      const r = await api.chat([
        { role: 'system', content: 'You fix code. Output ONLY the corrected code, no prose, no fences.' },
        { role: 'user', content: `Fix this ${active}:\n\n${code}` },
      ], { task_label: 'code_generation' });
      if (active === 'html') setHtml(r.text);
      else if (active === 'css') setCss(r.text);
      else setJs(r.text);
    } catch (e: any) { alert('ai fix error: ' + e.message); }
  };

  const downloadZip = async () => {
    const JSZip = (await import('jszip')).default;
    const zip = new JSZip();
    zip.file('index.html', html);
    zip.file('styles.css', css);
    zip.file('app.js', js);
    const blob = await zip.generateAsync({ type: 'blob' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'app.zip'; a.click();
  };

  return (
    <div className="pane">
      <div className="pane-row">
        <div className="col">
          <div className="panel" style={{ flex: '0 0 auto' }}>
            <div className="row">
              {(['vanilla','react','vue'] as const).map(k => (
                <button key={k} className={tpl === k ? 'primary' : ''} onClick={() => switchTpl(k)}>{k}</button>
              ))}
              <div className="spacer" style={{ flex: 1 }} />
              <button onClick={aiFix}>AI fix</button>
              <button onClick={downloadZip}>Download .zip</button>
            </div>
          </div>
          <div className="panel flex" style={{ minHeight: 0 }}>
            <div style={{ display: 'flex', gap: 4, marginBottom: 6 }}>
              {(['html','css','js'] as const).map(a => (
                <button key={a} className={active === a ? 'primary' : ''} onClick={() => setActive(a)}>{a.toUpperCase()}</button>
              ))}
            </div>
            <div style={{ flex: 1, minHeight: 0 }}>
              <Editor
                height="100%"
                language={active}
                value={active === 'html' ? html : active === 'css' ? css : js}
                onChange={(v) => {
                  if (active === 'html') setHtml(v || '');
                  else if (active === 'css') setCss(v || '');
                  else setJs(v || '');
                }}
                theme="vs-dark"
                options={{ minimap: { enabled: false }, fontSize: 13 }}
              />
            </div>
          </div>
        </div>
        <div className="col">
          <div className="panel flex" style={{ minHeight: 0, padding: 0 }}>
            <iframe ref={iframeRef} title="preview" style={{ width: '100%', height: '100%', border: 'none', background: 'white' }} />
          </div>
        </div>
      </div>
    </div>
  );
}
