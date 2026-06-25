import { useEffect, useState } from 'react';
import { api } from '../api';
import type { ProviderStatus } from '../types';

export default function SettingsPanel() {
  const [health, setHealth] = useState<{ providers: any[]; flags: any } | null>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    const tick = async () => {
      try { setHealth(await api.health()); setError(''); }
      catch (e: any) { setError(e.message); }
    };
    tick();
    const t = setInterval(tick, 5000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="pane">
      <div className="pane-row">
        <div className="col">
          <div className="panel">
            <h3>Provider Status</h3>
            {error && <div style={{ color: 'var(--red)' }}>{error}</div>}
            {health && (
              <table>
                <thead>
                  <tr><th>Name</th><th>Rate/min</th><th>Available</th><th>Mode</th><th>Breaker</th></tr>
                </thead>
                <tbody>
                  {health.providers.map((p: any) => (
                    <tr key={p.key}>
                      <td>{p.name}</td>
                      <td>{p.capacity}</td>
                      <td>{p.available.toFixed(1)}</td>
                      <td>
                        {p.configured
                          ? <span className="badge green">live</span>
                          : p.key === 'mock'
                            ? <span className="badge green">always-on</span>
                            : <span className="badge muted">needs key</span>}
                      </td>
                      <td>{p.breaker}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
          <div className="panel">
            <h3>Flags</h3>
            {health && (
              <div className="row" style={{ gap: 16 }}>
                <span>OMNI_LIVE = <b>{String(health.flags.live)}</b></span>
                <span>OMNI_ROS = <b>{String(health.flags.ros)}</b></span>
                <span>OMNI_RDT = <b>{String(health.flags.rdt)}</b></span>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
