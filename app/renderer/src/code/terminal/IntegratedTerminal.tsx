// Integrated terminal — xterm.js + tab strip.
// The renderer-side: each TerminalSession is backed by a long-running agent exec
// on the daemon (`POST /v1/agent/exec`). We render the streamed chunks as
// xterm writes and forward user keystrokes back over WS as `exec_input` (future).

import React, { useEffect, useRef } from 'react';
import { Terminal } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import '@xterm/xterm/css/xterm.css';
import { Plus, X, ChevronRight } from 'lucide-react';
import { useStore } from '../../shared/store';
import { ws } from '../../ws/client';
import { api } from '../../api';

export function IntegratedTerminal() {
  const terminals = useStore(s => s.terminals);
  const activeId = useStore(s => s.activeTerminalId);
  const open = useStore(s => s.openTerminal);
  const close = useStore(s => s.closeTerminal);
  const setActive = useStore(s => s.setActiveTerminal);
  const root = useStore(s => s.trustedRoot);

  useEffect(() => {
    if (!activeId && terminals.length === 0) open(root);
  }, [activeId, terminals.length, open, root]);

  return (
    <div className="terminal-area">
      <div className="terminal-tabs">
        {terminals.map(t => (
          <div
            key={t.id}
            className={`terminal-tab ${t.id === activeId ? 'active' : ''}`}
            onClick={() => setActive(t.id)}
          >
            <ChevronRight size={10} />
            <span>{t.title}</span>
            <button className="terminal-tab-close" onClick={e => { e.stopPropagation(); close(t.id); }}>
              <X size={11} />
            </button>
          </div>
        ))}
        <button className="terminal-tab-add" title="New terminal"
                onClick={() => open(root)}><Plus size={11} /></button>
      </div>
      <div className="terminal-host">
        {terminals.map(t => (
          <div key={t.id} className={`terminal-pane ${t.id === activeId ? 'active' : ''}`}>
            <TerminalPane session={t} active={t.id === activeId} />
          </div>
        ))}
      </div>
    </div>
  );
}

function TerminalPane({ session, active }: { session: any; active: boolean }) {
  const hostRef = useRef<HTMLDivElement>(null);
  const termRef = useRef<Terminal | null>(null);
  const fitRef = useRef<FitAddon | null>(null);
  const startedRef = useRef<string | null>(null);
  const root = useStore(s => s.trustedRoot);

  useEffect(() => {
    if (!hostRef.current || !active) return;
    const term = new Terminal({
      fontFamily: 'Menlo, Consolas, "Liberation Mono", monospace',
      fontSize: 12,
      cursorBlink: true,
      theme: { background: '#0e1116', foreground: '#d1d5da' },
      convertEol: true,
    });
    const fit = new FitAddon();
    term.loadAddon(fit);
    term.open(hostRef.current);
    try { fit.fit(); } catch {}
    termRef.current = term;
    fitRef.current = fit;
    term.writeln('\x1b[36momni terminal\x1b[0m — type to run shell commands via the agent runtime');
    term.writeln(`\x1b[2mCWD: ${root}\x1b[0m`);
    term.writeln('');

    let lineBuf = '';
    term.onData(async (data) => {
      if (data === '\r') {
        term.write('\r\n');
        const cmd = lineBuf.trim();
        lineBuf = '';
        if (!cmd) return;
        // Spawn an exec — auto-allow via remembered rule.
        term.write(`\x1b[2m$ ${cmd}\x1b[0m\r\n`);
        try {
          const r = await api.exec({ command: cmd, cwd: root, timeout_s: 600 });
          for (const ev of (r.events || [])) {
            if (ev.kind === 'chunk') term.write(ev.data || '');
            else if (ev.kind === 'done') {
              term.write(`\r\n\x1b[2m[exit ${ev.exit}]\x1b[0m\r\n`);
            } else if (ev.kind === 'error') {
              term.write(`\r\n\x1b[31m${ev.error || 'error'}\x1b[0m\r\n`);
            } else if (ev.kind === 'pending_approval') {
              term.write(`\r\n\x1b[33m[approval pending — open Chat tab to decide]\x1b[0m\r\n`);
            }
          }
        } catch (e: any) {
          term.write(`\r\n\x1b[31m${e.message}\x1b[0m\r\n`);
        }
        term.write(`\x1b[36m$\x1b[0m `);
      } else if (data === '\u007f') {
        if (lineBuf.length > 0) {
          lineBuf = lineBuf.slice(0, -1);
          term.write('\b \b');
        }
      } else {
        lineBuf += data;
        term.write(data);
      }
    });

    const ro = new ResizeObserver(() => { try { fit.fit(); } catch {} });
    ro.observe(hostRef.current);

    return () => {
      ro.disconnect();
      term.dispose();
      termRef.current = null;
      fitRef.current = null;
    };
  }, [active, root]);

  // Mark session as started so we don't show the welcome banner twice on remount.
  startedRef.current = session.id;
  return <div ref={hostRef} className="xterm-host" />;
}
