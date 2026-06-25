// JSON-RPC client (Codex-style). Wraps fetch(POST /rpc) with id tracking.

let _id = 0;

export class JsonRpcClient {
  private pending = new Map<number, { resolve: (v: any) => void; reject: (e: any) => void }>();

  async call(method: string, params: any = {}): Promise<any> {
    const id = ++_id;
    const body = { jsonrpc: '2.0', id, method, params };
    try {
      const r = await fetch('/rpc', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      });
      const j = await r.json();
      if (j.error) {
        throw new Error(`RPC ${method}: ${j.error.message || JSON.stringify(j.error)}`);
      }
      return j.result;
    } catch (e: any) {
      throw new Error(`RPC ${method}: ${e.message}`);
    }
  }

  initialize = () => this.call('initialize');
  discover   = () => this.call('rpc.discover');
  conversationStart = (messages: any[], task_label = 'general') =>
    this.call('conversation/start', { messages, task_label });
  jobsList   = () => this.call('job/list');
  jobsCreate = (params: any) => this.call('job/create', params);
  jobsCancel = (id: string) => this.call('job/cancel', { id });
  jobsStatus = (id: string) => this.call('job/status', { id });
}

export const rpc = new JsonRpcClient();
