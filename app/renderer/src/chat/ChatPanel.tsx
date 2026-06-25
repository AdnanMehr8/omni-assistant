// Codex-style Chat tab — main surface.
//
// Wires together: header, history cells + streaming cell, approval overlay,
// composer with @ + / popups, footer status bar, resume picker.

import React, { useEffect, useRef, useState } from 'react';
import { useStore } from '../shared/store';
import { ws } from '../ws/client';
import { ChatHeader } from './ChatHeader';
import { ChatFooter } from './ChatFooter';
import { ChatComposer } from './ChatComposer';
import { ResumePicker } from './ResumePicker';
import { ApprovalOverlay } from './ApprovalOverlay';
import { MessageCell, StreamingCell, ToolCallCell } from './MessageCell';

export default function ChatPanel() {
  const [showResume, setShowResume] = useState(false);
  const [activeOcChannel, setActiveOcChannel] = useState<string | null>(null);
  const [showOcSidebar, setShowOcSidebar] = useState(true);
  const loadInitial = useStore(s => s.loadInitial);
  const messages = useStore(s => s.messages);
  const streaming = useStore(s => s.streamingMessage);
  const appendUserMessage = useStore(s => s.appendUserMessage);
  const finalizeAssistantMessage = useStore(s => s.finalizeAssistantMessage);
  const pushStreamChunk = useStore(s => s.pushStreamChunk);
  const pushToolCall = useStore(s => s.pushToolCall);
  const updateToolCall = useStore(s => s.updateToolCall);
  const pushExecEvent = useStore(s => s.pushExecEvent);
  const pushApproval = useStore(s => s.pushApproval);
  const refreshApprovals = useStore(s => s.refreshApprovals);
  const toolCalls = useStore(s => s.toolCalls);
  const oc = useStore(s => s.openclaw);
  const ocMessages = oc.messages.filter(m => !activeOcChannel || m.channel_id === activeOcChannel);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadInitial();
    refreshApprovals();
    ws.connect();
    const off = ws.on((m: any) => {
      const t = m.type;
      if (t === 'chat' && m.chunk) pushStreamChunk(m.chunk, m.provider);
      else if (t === 'chat' && m.done) {
        const id = streaming?.id || '';
        finalizeAssistantMessage(id, m.provider);
      } else if (t === 'exec/chunk') pushExecEvent({ kind: 'chunk', ...m });
      else if (t === 'exec/done') pushExecEvent({ kind: 'done', ...m });
      else if (t === 'approval/requested') pushApproval(m.approval);
    });
    return () => { off(); };
    // We intentionally don't depend on `streaming` — we only need it on first render.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' });
  }, [messages.length, streaming?.text, toolCalls.length]);

  const submit = async (text: string) => {
    // Append the user message; record an in-flight assistant id we'll resolve
    // when the WS chunk stream ends.
    appendUserMessage(text);
    const assistantId = (typeof crypto !== 'undefined' && (crypto as any).randomUUID)
      ? (crypto as any).randomUUID()
      : Math.random().toString(36).slice(2);
    // Seed the streaming cell immediately so the UI shows we're thinking.
    pushStreamChunk('', '');
    // Override the streaming id with our known one.
    useStore.setState({ streamingMessage: { id: assistantId, text: '' } });

    const sent = ws.send({
      type: 'chat',
      messages: [{ role: 'user', content: text }],
      thread_id: useStore.getState().activeThreadId,
    });
    if (!sent) {
      // REST fallback.
      try {
        const r = await fetch('/v1/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            messages: [{ role: 'user', content: text }],
            use_memory: true,
          }),
        });
        const j = await r.json();
        pushStreamChunk(j.text, j.provider);
        finalizeAssistantMessage(assistantId, j.provider, j.tokens_in, j.tokens_out);
      } catch (e: any) {
        finalizeAssistantMessage(assistantId, 'error');
      }
    }
  };

  return (
    <div className="pane chat-pane" style={{ flexDirection: 'row' }}>
      {/* OpenClaw channel sidebar */}
      {oc.connected && showOcSidebar && (
        <div className="oc-sidebar">
          <div className="oc-sidebar-header">
            <span>Channels</span>
            <button className="ghost" style={{ padding: '0 4px', fontSize: 10 }}
                    onClick={() => setShowOcSidebar(false)}>✕</button>
          </div>
          <div className="oc-sidebar-list">
            {oc.channels.length === 0 && (
              <div className="oc-sidebar-empty">No channels connected</div>
            )}
            {oc.channels.map(ch => (
              <div key={ch.id}
                   className={`oc-channel-row ${activeOcChannel === ch.id ? 'active' : ''}`}
                   onClick={() => setActiveOcChannel(prev => prev === ch.id ? null : ch.id)}
                   title={`${ch.kind}: ${ch.name}`}>
                <span className={`status-dot ${ch.status === 'connected' ? 'green' : 'red'}`} />
                <span className="oc-channel-name">{ch.name}</span>
                <span className="oc-channel-kind">{ch.kind}</span>
              </div>
            ))}
            {oc.channels.length > 0 && (
              <div className="oc-sidebar-section">
                <span>Agents</span>
              </div>
            )}
            {oc.agents.map(ag => (
              <div key={ag.id} className="oc-agent-row" title={`${ag.name}: ${ag.capabilities.join(', ')}`}>
                <span className={`status-dot ${ag.status === 'online' ? 'green' : 'amber'}`} />
                <span className="oc-channel-name">{ag.name}</span>
              </div>
            ))}
          </div>
          <div className="oc-sidebar-footer">
            <button className="ghost" style={{ fontSize: 10, padding: '2px 6px' }}
                    onClick={() => useStore.getState().openclawDisconnect()}>
              Disconnect
            </button>
            <span className={`status-dot ${oc.connected ? 'green' : 'red'}`} />
          </div>
        </div>
      )}

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <ChatHeader onOpenResume={() => setShowResume(true)} />
        {!showOcSidebar && oc.connected && (
          <div className="oc-reconnect-bar">
            <button className="ghost" style={{ fontSize: 10, padding: '2px 6px' }}
                    onClick={() => setShowOcSidebar(true)}>📡 Show OpenClaw channels</button>
          </div>
        )}
        <div className="panel flex chat-body" ref={scrollRef}>
          {messages.length === 0 && toolCalls.length === 0 && !streaming && ocMessages.length === 0 && (
            <div className="empty">
              <h2>OMNI Chat</h2>
              <p>Ask anything. Use <kbd>/</kbd> for commands or <kbd>@</kbd> to mention a file.</p>
              {oc.connected && (
                <p className="muted">OpenClaw connected — toggle routing in the composer below to send via channels.</p>
              )}
            </div>
          )}
          {messages.map(m => <MessageCell key={m.id} message={m} />)}
          {toolCalls.map(tc => <ToolCallCell key={tc.id} tool={tc} />)}
          {streaming && <StreamingCell text={streaming.text} provider={streaming.provider} />}
          {ocMessages.map((m, i) => (
            <div key={m.id || i} className={`msg ${m.role}`} style={{ borderLeft: '2px solid var(--purple)', marginLeft: 4 }}>
              <div style={{ fontSize: 10, color: 'var(--muted)', marginBottom: 4, display: 'flex', gap: 6 }}>
                <span style={{ color: 'var(--purple)' }}>OpenClaw</span>
                {m.sender && <span>· {m.sender}</span>}
                <span>· {new Date(m.ts).toLocaleTimeString()}</span>
              </div>
              <div style={{ whiteSpace: 'pre-wrap' }}>{m.content}</div>
            </div>
          ))}
        </div>
        <ChatComposer
          onSubmit={submit}
          onOpenResume={() => setShowResume(true)}
          openclawChannelId={activeOcChannel}
        />
        <ChatFooter />
        <ApprovalOverlay />
        <ResumePicker open={showResume} onClose={() => setShowResume(false)} />
      </div>
    </div>
  );
}
