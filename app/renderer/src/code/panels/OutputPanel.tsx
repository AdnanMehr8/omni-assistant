// Output panel — captures recent exec events.

import React, { useEffect, useRef } from 'react';
import { useStore } from '../../shared/store';

export function OutputPanel() {
  const events = useStore(s => s.execEvents);
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    ref.current?.scrollTo({ top: ref.current.scrollHeight });
  }, [events.length]);
  return (
    <div className="panel-output" ref={ref}>
      {events.length === 0 && <div className="muted" style={{ padding: 12 }}>No output yet.</div>}
      {events.slice(-500).map((e, i) => (
        <div key={i} className={`output-row output-${e.kind}`}>
          <span className="output-kind">{e.kind}</span>
          <span className="output-pid">{e.pid || e.exec_id || ''}</span>
          <span className="output-data">{e.data || e.command || e.error || ''}</span>
        </div>
      ))}
    </div>
  );
}
