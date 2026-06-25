import { useEffect, useState } from 'react';
import { api } from '../api';
import type { Job } from '../types';

const KNOWN_TASKS = [
  'omni.work.tasks.debug_task',
  'omni.work.tasks.chat_task',
  'omni.work.tasks.crypto_scan_task',
  'omni.work.tasks.memory_maintenance_task',
  'omni.work.tasks.health_ping_task',
  'omni.work.tasks.reembed_task',
];

export default function JobsPanel() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [name, setName] = useState('hourly-scan');
  const [task, setTask] = useState('omni.work.tasks.health_ping_task');
  const [cron, setCron] = useState('*/30 * * * *');
  const [interval, setInterval] = useState(0);
  const [paramsJson, setParamsJson] = useState('{}');
  const [error, setError] = useState('');

  const refresh = async () => {
    try { setJobs((await api.jobsList()).jobs); } catch (e: any) { setError(e.message); }
  };

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 5000);
    return () => clearInterval(t);
  }, []);

  const submit = async () => {
    setError('');
    try {
      const body: any = { name, task };
      if (cron) body.cron = cron;
      else if (interval > 0) body.interval = interval;
      else throw new Error('specify cron or interval');
      body.params = JSON.parse(paramsJson || '{}');
      await api.jobCreate(body);
      await refresh();
    } catch (e: any) { setError(e.message); }
  };

  const cancel = async (id: string) => {
    await api.jobCancel(id);
    await refresh();
  };

  return (
    <div className="pane">
      <div className="pane-row">
        <div className="col" style={{ maxWidth: 380 }}>
          <div className="panel">
            <h3>New Job</h3>
            <div className="grid-2">
              <div>
                <label>Name</label>
                <input value={name} onChange={e => setName(e.target.value)} style={{ width: '100%' }} />
              </div>
              <div>
                <label>Task</label>
                <select value={task} onChange={e => setTask(e.target.value)} style={{ width: '100%' }}>
                  {KNOWN_TASKS.map(t => <option key={t} value={t}>{t.split('.').pop()}</option>)}
                </select>
              </div>
            </div>
            <div className="row" style={{ marginTop: 8 }}>
              <div style={{ flex: 1 }}>
                <label>Cron</label>
                <input value={cron} onChange={e => setCron(e.target.value)} style={{ width: '100%' }} />
              </div>
              <div style={{ width: 80 }}>
                <label>Or int (s)</label>
                <input type="number" value={interval} onChange={e => setInterval(Number(e.target.value))} style={{ width: '100%' }} />
              </div>
            </div>
            <label style={{ marginTop: 8, display: 'block' }}>Params (JSON)</label>
            <textarea value={paramsJson} onChange={e => setParamsJson(e.target.value)} />
            <button onClick={submit} className="primary" style={{ marginTop: 8, width: '100%' }}>Create Job</button>
            {error && <div style={{ color: 'var(--red)', marginTop: 8, fontSize: 12 }}>{error}</div>}
          </div>
        </div>
        <div className="col">
          <div className="panel flex" style={{ minHeight: 0, overflow: 'auto' }}>
            <h3>Jobs ({jobs.length})</h3>
            <table>
              <thead>
                <tr>
                  <th>ID</th><th>Name</th><th>Schedule</th><th>Task</th><th>Status</th><th></th>
                </tr>
              </thead>
              <tbody>
                {jobs.map(j => (
                  <tr key={j.id}>
                    <td style={{ fontFamily: 'monospace' }}>{j.id}</td>
                    <td>{j.name}</td>
                    <td>{j.cron ? `cron ${j.cron}` : `every ${(j.interval_sec ?? j.interval_s ?? 0)}s`}</td>
                    <td style={{ fontFamily: 'monospace', fontSize: 11 }}>{j.task}</td>
                    <td>
                      <span className={`badge ${j.status === 'success' ? 'green' : j.status === 'failed' ? 'red' : j.status === 'running' ? 'amber' : 'muted'}`}>
                        {j.status}
                      </span>
                    </td>
                    <td>
                      <button onClick={() => cancel(j.id)} disabled={j.status === 'canceled'}>Cancel</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {jobs.length === 0 && <div style={{ color: 'var(--muted)', padding: 16 }}>No jobs yet. Create one with the form on the left.</div>}
          </div>
        </div>
      </div>
    </div>
  );
}
