// Mini Codex chat panel — reuses the chat composer + thread switcher in the
// auxiliary bar. Re-imports the same store so state is shared with the main
// Chat tab.

import React, { useEffect, useRef, useState } from 'react';
import { useStore } from '../../shared/store';
import { ChatComposer } from '../../chat/ChatComposer';
import { ChatHeader } from '../../chat/ChatHeader';
import { MessageCell, StreamingCell } from '../../chat/MessageCell';
import { ApprovalOverlay } from '../../chat/ApprovalOverlay';
import { ResumePicker } from '../../chat/ResumePicker';
import { ws } from '../../ws/client';

export function ChatAuxView() {
  const [open, setOpen] = useState(false);
  const messages = useStore(s => s.messages);
  const streaming = useStore(s => s.streamingMessage);
  const pushStreamChunk = useStore(s => s.pushStreamChunk);
  const finalizeAssistantMessage = useStore(s => s.finalizeAssistantMessage);
  const appendUserMessage = useStore(s => s.appendUserMessage);
  const pushApproval = useStore(s => s.pushApproval);
  const refreshApprovals = useStore(s => s.refreshApprovals);
  const loadInitial = useStore(s => s.loadInitial);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadInitial();
    refreshApprovals();
    ws.connect();
    const off = ws.on((m: any) => {
      if (m.type === 'chat' && m.chunk) pushStreamChunk(m.chunk, m.provider);
      else if (m.type === 'chat' && m.done && streaming?.id) finalizeAssistantMessage(streaming.id, m.provider);
      else if (m.type === 'approval/requested') pushApproval(m.approval);
    });
    return () => off();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    ref.current?.scrollTo({ top: ref.current.scrollHeight });
  }, [messages.length, streaming?.text]);

  const submit = async (text: string) => {
    appendUserMessage(text);
    const id = (crypto as any)?.randomUUID?.() || Math.random().toString(36).slice(2);
    useStore.setState({ streamingMessage: { id, text: '' } });
    const sent = ws.send({ type: 'chat', messages: [{ role: 'user', content: text }] });
    if (!sent) {
      try {
        const r = await fetch('/v1/chat', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ messages: [{ role: 'user', content: text }] }),
        });
        const j = await r.json();
        pushStreamChunk(j.text, j.provider);
        finalizeAssistantMessage(id, j.provider);
      } catch {}
    }
  };

  return (
    <div className="view view-chat-aux">
      <ChatHeader onOpenResume={() => setOpen(true)} />
      <div className="aux-chat-body" ref={ref}>
        {messages.map(m => <MessageCell key={m.id} message={m} />)}
        {streaming && <StreamingCell text={streaming.text} provider={streaming.provider} />}
      </div>
      <ChatComposer onSubmit={submit} onOpenResume={() => setOpen(true)} />
      <ApprovalOverlay />
      <ResumePicker open={open} onClose={() => setOpen(false)} />
    </div>
  );
}
