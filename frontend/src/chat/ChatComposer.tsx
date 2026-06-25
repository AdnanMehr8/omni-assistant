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
}

export function ChatComposer({ onSubmit, onOpenResume }: Props) {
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
      // @-mention at end.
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
    onSubmit(t);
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
      <div className="composer-hint">
        <span><kbd>Enter</kbd> send · <kbd>Shift+Enter</kbd> newline · <kbd>/</kbd> commands · <kbd>@</kbd> files</span>
      </div>
    </div>
  );
}
