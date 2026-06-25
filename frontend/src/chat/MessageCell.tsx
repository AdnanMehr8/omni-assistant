// Renders one message or tool-call bubble.
// Mirrors Codex's `HistoryCell` rendering.

import React from 'react';
import { useStore } from '../shared/store';
import { ThumbsUp, ThumbsDown, Terminal as TermIcon, FileText, Search } from 'lucide-react';
import { api } from '../api';
import type { AgentMessage, ToolCall } from '../types';

export function MessageCell({ message }: { message: AgentMessage }) {
  const isUser = message.role === 'user';
  const isTool = message.role === 'tool';
  return (
    <div className={`msg ${message.role}`}>
      {!isTool && (
        <div className="msg-content">
          {message.content || <span className="muted">…</span>}
        </div>
      )}
      {isTool && message.tool_payload && (
        <ToolPayload name={message.tool_name} payload={message.tool_payload} />
      )}
      {!isUser && message.id && (
        <MessageMeta message={message} />
      )}
    </div>
  );
}

function MessageMeta({ message }: { message: AgentMessage }) {
  return (
    <div className="meta">
      <button title="Good response"
        className={message.feedback === 'positive' ? 'primary' : ''}
        onClick={() => api.feedback(message.id, true).catch(() => {})}>👍</button>
      <button title="Bad response"
        className={message.feedback === 'negative' ? 'danger' : ''}
        onClick={() => api.feedback(message.id, false).catch(() => {})}>👎</button>
      {message.provider && <span>· {message.provider}</span>}
      {message.tokens_in != null && <span>· in={message.tokens_in} out={message.tokens_out ?? 0}</span>}
    </div>
  );
}

function ToolPayload({ name, payload }: { name?: string | null; payload: any }) {
  if (!name) return <pre className="tool-payload">{JSON.stringify(payload, null, 2)}</pre>;
  if (name === 'exec') {
    return (
      <div className="tool-exec">
        <div className="tool-exec-header"><TermIcon size={12} /> {payload.command}</div>
        <pre className="tool-exec-out">{(payload.output || '').slice(0, 4000)}</pre>
      </div>
    );
  }
  if (name === 'fs_read') {
    return (
      <div className="tool-fs">
        <div className="tool-fs-header"><FileText size={12} /> {payload.path}</div>
        {payload.is_binary
          ? <em className="muted">binary file, {payload.size} bytes</em>
          : <pre className="tool-fs-body">{(payload.content || '').slice(0, 4000)}</pre>}
      </div>
    );
  }
  if (name === 'fs_apply_patch') {
    return (
      <div className="tool-fs">
        <div className="tool-fs-header">📝 patch: {payload.path}</div>
        <pre className="tool-fs-body">{payload.unified_diff || '(applied)'}</pre>
      </div>
    );
  }
  if (name === 'fs_search') {
    return (
      <div className="tool-fs">
        <div className="tool-fs-header"><Search size={12} /> search: {payload.query}</div>
        <div className="muted">{payload.count ?? 0} hits</div>
      </div>
    );
  }
  return <pre className="tool-payload">{JSON.stringify(payload, null, 2)}</pre>;
}

export function ToolCallCell({ tool }: { tool: ToolCall }) {
  return (
    <div className={`msg tool tool-${tool.name}`}>
      <div className="tool-title">{tool.name}{tool.error ? ' — error' : ''}</div>
      <pre className="tool-input">{JSON.stringify(tool.input, null, 2).slice(0, 800)}</pre>
      {tool.output && <pre className="tool-output">{JSON.stringify(tool.output, null, 2).slice(0, 4000)}</pre>}
    </div>
  );
}

export function StreamingCell({ text, provider }: { text: string; provider?: string }) {
  return (
    <div className="msg assistant streaming">
      <div className="msg-content">{text || '…'}<span className="caret">▌</span></div>
      {provider && <div className="meta">streaming via {provider}</div>}
    </div>
  );
}
