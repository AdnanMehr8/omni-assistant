import { useState } from 'react';
import { api } from '../api';
import type { MissionPlan } from '../types';

export default function RoboticsPanel() {
  const [text, setText] = useState('go to the kitchen and find the red cup');
  const [plan, setPlan] = useState<MissionPlan | null>(null);
  const [log, setLog] = useState<string[]>([]);
  const [joints, setJoints] = useState('0.1,0.2');
  const [fkResult, setFkResult] = useState<string>('');

  const parse = async () => {
    try {
      const r = await api.robotParse(text);
      setPlan(r);
    } catch (e: any) { alert('parse error: ' + e.message); }
  };

  const run = async () => {
    setLog([]);
    try {
      const r = await api.robotRun(text, true);
      setLog(r.log || []);
    } catch (e: any) { alert('run error: ' + e.message); }
  };

  const fk = async () => {
    try {
      const jointList = joints.split(',').map(s => parseFloat(s.trim())).filter(n => !Number.isNaN(n));
      const r = await api.robotFk('two_link', jointList);
      setFkResult(JSON.stringify(r, null, 2));
    } catch (e: any) { alert('fk error: ' + e.message); }
  };

  return (
    <div className="pane">
      <div className="pane-row">
        <div className="col">
          <div className="panel">
            <h3>Command</h3>
            <textarea value={text} onChange={e => setText(e.target.value)} />
            <div className="row" style={{ marginTop: 8 }}>
              <button onClick={parse} className="primary">Parse</button>
              <button onClick={run}>Run (sim)</button>
            </div>
            {plan && (
              <div style={{ marginTop: 12 }}>
                <h3 style={{ marginTop: 0 }}>Plan (confidence {plan.confidence.toFixed(2)})</h3>
                {plan.needs_clarification && <div style={{ color: 'var(--amber)' }}>Needs clarification: {plan.clarification}</div>}
                <ol style={{ paddingLeft: 18 }}>
                  {plan.subtasks.map((s, i) => (
                    <li key={i}>
                      <strong>{s.type}</strong>{s.target ? ` → ${s.target}` : ''}{s.action ? ` (${s.action})` : ''}
                    </li>
                  ))}
                </ol>
              </div>
            )}
          </div>
          <div className="panel">
            <h3>Arm (MathLib)</h3>
            <div className="row">
              <label>joints</label>
              <input value={joints} onChange={e => setJoints(e.target.value)} style={{ width: 160 }} />
              <button onClick={fk}>FK via router</button>
            </div>
            {fkResult && <pre style={{ marginTop: 8, fontSize: 11 }}>{fkResult}</pre>}
          </div>
        </div>
        <div className="col">
          <div className="panel flex" style={{ minHeight: 0, overflow: 'auto' }}>
            <h3>Mission Log</h3>
            {log.length === 0 && <div style={{ color: 'var(--muted)' }}>Run a mission to see logs.</div>}
            {log.map((line, i) => (
              <div key={i} style={{ fontFamily: 'monospace', fontSize: 12, marginBottom: 4 }}>{line}</div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
