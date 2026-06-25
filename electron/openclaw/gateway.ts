// OpenClaw Gateway Protocol client.
//
// Manages a WebSocket connection to the OpenClaw Gateway daemon (port 18789 by
// default). The renderer talks to this module through IPC, not directly.
//
// Gateway Protocol basics (from openclaw-main/packages/gateway-protocol/):
//   - Connect: open WS, send {type:"connect", version:1}
//   - Request/response: {type:"request", method, params, id}
//     → response: {type:"response", id, result} | {type:"error", id, error}
//   - Events (server→client): {type:"event", event, data}

import * as net from 'node:net';
import * as http from 'node:http';
import { EventEmitter } from 'node:events';

export interface OpenClawConfig {
  host: string;
  port: number;
}

export interface OpenClawChannel {
  id: string;
  name: string;
  kind: string;       // 'whatsapp' | 'telegram' | 'discord' | etc.
  status: 'connected' | 'disconnected' | 'error';
}

export interface OpenClawAgent {
  id: string;
  name: string;
  capabilities: string[];
  status: 'online' | 'offline' | 'busy';
}

export interface OpenClawMessage {
  id: string;
  channel_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  sender?: string;
  ts: number;
}

// Events emitted by the GatewayClient
export interface GatewayEvents {
  'connected': [];
  'disconnected': [];
  'message': [msg: OpenClawMessage];
  'channels': [channels: OpenClawChannel[]];
  'agents': [agents: OpenClawAgent[]];
  'error': [err: Error];
}

export class GatewayClient extends EventEmitter {
  private ws: WebSocket | null = null;
  private config: OpenClawConfig;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private _connected = false;
  private requestId = 0;
  private pending = new Map<number, { resolve: Function; reject: Function; timer: ReturnType<typeof setTimeout> }>();

  constructor(config: OpenClawConfig = { host: '127.0.0.1', port: 18789 }) {
    super();
    this.config = config;
  }

  get connected() { return this._connected; }

  connect(): void {
    if (this.ws) return;
    const url = `ws://${this.config.host}:${this.config.port}/ws`;
    try {
      this.ws = new WebSocket(url);
    } catch (e) {
      this._scheduleReconnect();
      return;
    }

    this.ws.onopen = () => {
      // Send handshake
      this._sendRaw({ type: 'connect', version: 1 });
      this._connected = true;
      this.emit('connected');
      // Fetch initial state
      this.listChannels().catch(() => {});
      this.listAgents().catch(() => {});
    };

    this.ws.onmessage = (ev: MessageEvent) => {
      let msg: any;
      try { msg = JSON.parse(ev.data as string); } catch { return; }

      if (msg.type === 'response' && msg.id) {
        const p = this.pending.get(msg.id);
        if (p) {
          clearTimeout(p.timer);
          this.pending.delete(msg.id);
          p.resolve(msg.result);
        }
      } else if (msg.type === 'error' && msg.id) {
        const p = this.pending.get(msg.id);
        if (p) {
          clearTimeout(p.timer);
          this.pending.delete(msg.id);
          p.reject(new Error(msg.error?.message || 'OpenClaw RPC error'));
        }
      } else if (msg.type === 'event') {
        this._handleEvent(msg.event, msg.data);
      }
    };

    this.ws.onclose = () => {
      this._connected = false;
      this.ws = null;
      // Reject all pending requests
      for (const [id, p] of this.pending) {
        clearTimeout(p.timer);
        p.reject(new Error('OpenClaw disconnected'));
      }
      this.pending.clear();
      this.emit('disconnected');
      this._scheduleReconnect();
    };

    this.ws.onerror = () => {};
  }

  disconnect(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this._connected = false;
  }

  // ── Public API ──────────────────────────────────────────────────────────

  /** Send a chat message to a specific OpenClaw channel. */
  async sendMessage(channelId: string, content: string, sender?: string): Promise<any> {
    return this._request('channels/send', { channel_id: channelId, content, sender });
  }

  /** List all connected channels. */
  async listChannels(): Promise<OpenClawChannel[]> {
    const result = await this._request('channels/list', {});
    const channels: OpenClawChannel[] = (result?.channels || result || []).map((c: any) => ({
      id: c.id || c.channel_id,
      name: c.name || c.channel_id,
      kind: c.kind || c.type || 'unknown',
      status: c.status || 'connected',
    }));
    this.emit('channels', channels);
    return channels;
  }

  /** List discoverable agents. */
  async listAgents(): Promise<OpenClawAgent[]> {
    const result = await this._request('agents/list', {});
    const agents: OpenClawAgent[] = (result?.agents || result || []).map((a: any) => ({
      id: a.id || a.agent_id,
      name: a.name || a.id,
      capabilities: a.capabilities || [],
      status: a.status || 'offline',
    }));
    this.emit('agents', agents);
    return agents;
  }

  /** Get the gateway health status. */
  async health(): Promise<any> {
    return this._request('health', {});
  }

  // ── Internal ────────────────────────────────────────────────────────────

  private _request(method: string, params: any = {}): Promise<any> {
    return new Promise((resolve, reject) => {
      if (!this._connected || !this.ws) {
        reject(new Error('OpenClaw not connected'));
        return;
      }
      const id = ++this.requestId;
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`OpenClaw request timed out: ${method}`));
      }, 10000);
      this.pending.set(id, { resolve, reject, timer });
      this._sendRaw({ type: 'request', id, method, params });
    });
  }

  private _sendRaw(msg: any): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(msg));
    }
  }

  private _handleEvent(event: string, data: any): void {
    switch (event) {
      case 'message':
      case 'chat':
        this.emit('message', {
          id: data.id || data.message_id,
          channel_id: data.channel_id,
          role: data.role || 'user',
          content: data.content || data.text || '',
          sender: data.sender || data.from,
          ts: data.ts || data.timestamp || Date.now(),
        });
        break;
      case 'channels/updated':
      case 'channels/changed':
        this.listChannels().catch(() => {});
        break;
      case 'agents/presence':
      case 'agents/updated':
        this.listAgents().catch(() => {});
        break;
      case 'error':
        this.emit('error', new Error(data?.message || 'OpenClaw gateway error'));
        break;
    }
  }

  private _scheduleReconnect(): void {
    if (this.reconnectTimer) return;
    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.connect();
    }, 3000);
  }
}
