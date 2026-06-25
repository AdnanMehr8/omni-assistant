// Chat composer — input box with @-mentions + slash command popup.

import React, { useEffect, useRef, useState } from 'react';
import { Send, AtSign, Command, Plus } from 'lucide-react';
import { useStore } from '../shared/store';
import { api } from '../api';
import { SlashPopup } from './SlashPopup';
import { FileSearchPopup } from './FileSearchPopup';
import { buildRuntimeRegistry, filterCommands } from './slashRegistry';
import type { SlashCommandSpec, SlashContext } from '../types';

interface Props {
  onSubmit: (text: string) => void;
  onOpenResume: () => void;
  /** When set, routes the message through OpenClaw instead of OMNI. */
  openclawChannelId?: string | null;
  onRouteModeChange?: (mode: 'omni' | 'openclaw' | 'auto') => void;
}

export function ChatComposer({ onSubmit, onOpenResume, openclawChannelId, onRouteModeChange }: Props) {
  const [text, setText] = useState('');
  const [slashQuery, setSlashQuery] = useState('');
  const [showSlash, setShowSlash] = useState(false);
  const [atQuery, setAtQuery] = useState('');
  const [showAt, setShowAt] = useState(false);
  const [slashIdx, setSlashIdx] = useState(0);
  const [atIdx, setAtIdx] = useState(0);

  const ref = useRef<HTMLTextAreaElement>(null);
  const skills = useStore(s => s.skills);
  const store = useStore();
  const routeMode = useStore(s => s.openclaw.routingMode);
  const ocConnected = useStore(s => s.openclaw.connected);

  const registry = buildRuntimeRegistry(skills);
  const filtered = filterCommands(slashQuery, registry);

  useEffect(() => {
    // Detect /command at start of input.
    if (text.startsWith('/')) {
      const m = text.match(/^\/(\S*)/);
      setSlashQuery(m ? m[1] : '');
      setShowSlash(true);
      setShowAt(false);
      setSlashIdx(0);
    } else if (/@(\S*)$/.test(text)) {
      const m = text.match(/@(\S*)$/)!;
      setAtQuery(m[1]);
      setShowAt(true);
      setShowSlash(false);
      setAtIdx(0);
    } else {
      setShowSlash(false);
      setShowAt(false);
    }
  }, [text]);

  const runSlash = async (cmd: SlashCommandSpec) => {
    const ctx: SlashContext = {
      composerText: text,
      args: '',
      setComposer: setText,
      submit: onSubmit,
      store,
      api,
      ws: (window as any)._ws,
    };
    setText('');
    setShowSlash(false);
    await cmd.run(ctx);
  };

  const pickFile = (path: string) => {
    const mention = `@${path} `;
    setText(text + (text.endsWith(' ') || text === '' ? '' : ' ') + mention);
    setShowAt(false);
  };

  const submit = () => {
    const t = text.trim();
    if (!t) return;
    setText('');
    setShowSlash(false);
    setShowAt(false);

    // Route through OpenClaw if mode is 'openclaw', or if 'auto' and a channel is selected
    const shouldRouteToOC = routeMode === 'openclaw'
      || (routeMode === 'auto' && openclawChannelId);

    if (shouldRouteToOC && openclawChannelId) {
      // Send via OpenClaw gateway
      const win = window as any;
      if (win.OMNI?.openclaw?.send) {
        win.OMNI.openclaw.send(openclawChannelId, t).catch(console.warn);
      }
      // Show a local echo in the OpenClaw messages
      useStore.getState().openclawPushMessage({
        id: 'local-' + Date.now(),
        channel_id: openclawChannelId,
        role: 'user',
        content: t,
        ts: Date.now(),
      });
    } else {
      // Normal OMNI route
      onSubmit(t);
    }
  };

  const onKey = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (showSlash && filtered.length) {
      if (e.key === 'ArrowDown') { e.preventDefault(); setSlashIdx(i => Math.min(filtered.length - 1, i + 1)); return; }
      if (e.key === 'ArrowUp')   { e.preventDefault(); setSlashIdx(i => Math.max(0, i - 1)); return; }
      if (e.key === 'Tab' || e.key === 'Enter') {
        e.preventDefault();
        runSlash(filtered[slashIdx]);
        return;
      }
      if (e.key === 'Escape') { setShowSlash(false); return; }
    }
    if (showAt) {
      if (e.key === 'Escape') { setShowAt(false); return; }
    }
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  return (
    <div className="chat-composer">
      {showSlash && (
        <SlashPopup
          query={slashQuery}
          commands={filtered}
          selectedIndex={slashIdx}
          onSelect={runSlash}
          onHover={setSlashIdx}
        />
      )}
      {showAt && (
        <FileSearchPopup
          query={atQuery}
          selectedIndex={atIdx}
          onSelect={(m) => pickFile(m.path)}
          onHover={setAtIdx}
        />
      )}
      <div className="composer-row">
        <button className="composer-icon" title="New thread" onClick={onOpenResume}><Plus size={14} /></button>
        <button className="composer-icon" title="Insert @-mention" onClick={() => setText(text + '@')}><AtSign size={14} /></button>
        <button className="composer-icon" title="Insert /command" onClick={() => setText(text + '/')}><Command size={14} /></button>
        <textarea
          ref={ref}
          value={text}
          onChange={e => setText(e.target.value)}
          onKeyDown={onKey}
          rows={2}
          placeholder="Ask OMNI anything — use / for commands or @ for files…"
          className="composer-input"
        />
        <button className="primary composer-send" onClick={submit}><Send size={14} /> Send</button>
      </div>
      <div className="composer-row" style={{ marginTop: 4, gap: 4 }}>
        {/* Routing mode toggle */}
        <div className="route-toggle" title="Route messages to OMNI daemon, OpenClaw gateway, or auto-detect">
          <button
            className={`route-btn ${routeMode === 'omni' || routeMode === 'auto' ? 'active-omni' : ''}`}
            onClick={() => {
              useStore.getState().openclawSetRoutingMode(
                routeMode === 'openclaw' ? 'auto' : routeMode === 'auto' ? 'omni' : 'openclaw'
              );
            }}
          >
            {routeMode === 'openclaw' ? '🔀 OC' : routeMode === 'auto' ? (openclawChannelId ? '🔀 OC→' : '⚡ OMNI') : '⚡ OMNI'}
          </button>
        </div>
        {openclawChannelId && (
          <span className="muted" style={{ fontSize: 10, display: 'inline-flex', alignItems: 'center', gap: 4, flex: 1 }}>
            📨 {openclawChannelId.slice(0, 20)}
          </span>
        )}
        {!ocConnected && routeMode === 'openclaw' && (
          <span className="muted" style={{ fontSize: 10, color: 'var(--amber)' }}>OC offline</span>
        )}
        <span style={{ marginLeft: 'auto', fontSize: 10, color: 'var(--muted-2)' }}>
          <kbd>Enter</kbd> send · <kbd>Shift+Enter</kbd> newline · <kbd>/</kbd> commands · <kbd>@</kbd> files
        </span>
      </div>
    </div>
  );
}
