import { useEffect, useRef, useState } from 'react';
import { api } from '../api';

export default function DesignCanvas() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const fabricRef = useRef<any>(null);
  const [color, setColor] = useState('#58a6ff');
  const [brief, setBrief] = useState('');
  const [palette, setPalette] = useState<string[]>([]);

  useEffect(() => {
    let disposed = false;
    (async () => {
      const fabric = await import('fabric').then(m => (m as any).fabric ?? m).catch(() => null);
      if (!fabric || disposed) return;
      if (!canvasRef.current) return;
      const c = new fabric.Canvas(canvasRef.current, { backgroundColor: '#fff', width: 800, height: 600 });
      fabricRef.current = { fabric, c };
    })();
    return () => {
      disposed = true;
      try { fabricRef.current?.c?.dispose?.(); } catch {}
    };
  }, []);

  const addRect = () => {
    const f = fabricRef.current; if (!f) return;
    f.c.add(new f.fabric.Rect({ left: 100, top: 100, width: 160, height: 100, fill: color }));
  };
  const addText = () => {
    const f = fabricRef.current; if (!f) return;
    f.c.add(new f.fabric.Textbox('Heading', { left: 120, top: 80, fontSize: 32, fill: color }));
  };
  const addCircle = () => {
    const f = fabricRef.current; if (!f) return;
    f.c.add(new f.fabric.Circle({ left: 200, top: 200, radius: 50, fill: color }));
  };

  const exportPNG = () => {
    const f = fabricRef.current; if (!f) return;
    const url = f.c.toDataURL({ format: 'png' });
    const a = document.createElement('a'); a.href = url; a.download = 'design.png'; a.click();
  };
  const exportSVG = () => {
    const f = fabricRef.current; if (!f) return;
    const svg = f.c.toSVG();
    const blob = new Blob([svg], { type: 'image/svg+xml' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'design.svg'; a.click();
  };

  const aiPalette = async () => {
    try {
      const r = await api.chat([{ role: 'user', content: `Generate a JSON array of 5 hex color codes (no commentary) for the design brief: ${brief || 'a clean, modern tech brand palette'}` }], { task_label: 'design' });
      const m = r.text.match(/\[(#[0-9a-fA-F]{6}(?:\s*,\s*#[0-9a-fA-F]{6})*)\]/);
      if (m) setPalette(m[1].split(',').map((s: string) => s.trim()));
    } catch (e: any) { alert('palette error: ' + e.message); }
  };

  return (
    <div className="pane">
      <div className="pane-row">
        <div className="col">
          <div className="panel" style={{ padding: 8, flex: '0 0 auto' }}>
            <div className="row" style={{ gap: 6, flexWrap: 'wrap' }}>
              <button onClick={addText}>T</button>
              <button onClick={addRect}>▭</button>
              <button onClick={addCircle}>⊙</button>
              <input type="color" value={color} onChange={e => setColor(e.target.value)} style={{ width: 32, padding: 0 }} />
              <button onClick={exportPNG}>Export PNG</button>
              <button onClick={exportSVG}>Export SVG</button>
            </div>
          </div>
          <div className="panel flex" style={{ padding: 8, minHeight: 0 }}>
            <canvas ref={canvasRef} style={{ maxWidth: '100%', maxHeight: '100%' }} />
          </div>
        </div>
        <div className="col" style={{ maxWidth: 320 }}>
          <div className="panel">
            <h3>AI Tools</h3>
            <textarea value={brief} onChange={e => setBrief(e.target.value)} placeholder="Design brief..." />
            <div className="row" style={{ marginTop: 8 }}>
              <button className="primary" onClick={aiPalette}>Suggest palette</button>
            </div>
            {palette.length > 0 && (
              <div className="row" style={{ marginTop: 8, gap: 4, flexWrap: 'wrap' }}>
                {palette.map((c, i) => (
                  <div key={i} title={c} onClick={() => setColor(c)} style={{
                    width: 32, height: 32, borderRadius: 4, background: c, cursor: 'pointer', border: '1px solid var(--border)',
                  }} />
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
