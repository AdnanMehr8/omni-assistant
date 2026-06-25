// Extended WebSocket client for chat + agent runtime events.
// Connects to /ws and fans out messages to registered handlers by event type.

export type WSHandler = (msg: any) => void;

export interface WSClientOpts {
  url?: string;
  reconnectMs?: number;
}

export class WsClient {
  private ws: WebSocket | null = null;
  private url: string;
  private handlers: Set<WSHandler> = new Set();
  private reconnectMs: number;

  constructor(opts: WSClientOpts = {}) {
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    this.url = opts.url || `${proto}//${window.location.host}/ws`;
    this.reconnectMs = opts.reconnectMs ?? 1500;
  }

  connect() {
    if (this.ws) return;
    try {
      this.ws = new WebSocket(this.url);
    } catch (e) {
      this._scheduleReconnect();
      return;
    }
    this.ws.onopen = () => {};
    this.ws.onmessage = (ev) => {
      let parsed: any = {};
      try { parsed = JSON.parse(ev.data); } catch { return; }
      this.handlers.forEach(h => h(parsed));
    };
    this.ws.onclose = () => {
      this.ws = null;
      this._scheduleReconnect();
    };
    this.ws.onerror = () => {};
  }

  private _scheduleReconnect() {
    setTimeout(() => this.connect(), this.reconnectMs);
  }

  on(h: WSHandler) { this.handlers.add(h); return () => { this.handlers.delete(h); }; }
  off(h: WSHandler) { this.handlers.delete(h); }

  send(obj: any): boolean {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(obj));
      return true;
    }
    return false;
  }

  close() {
    if (this.ws) this.ws.close();
  }
}

// Singleton (matches the pre-existing ws/client.ts).
export const ws = new WsClient();
