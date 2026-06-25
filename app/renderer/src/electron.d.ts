// Type declarations for the Electron preload bridge.
// These match the `api` object exposed in electron/preload.ts.

interface OmniElectronApi {
  daemon: {
    status: () => Promise<{ url: string; up: boolean; spawned_by_us: boolean }>;
  };
  jsonrpc: {
    call: (method: string, params: any) => Promise<any>;
  };
  shell: {
    openExternal: (url: string) => Promise<boolean>;
  };
  dialog: {
    openWorkspace: () => Promise<string | null>;
  };
  agent: {
    approvalDecide: (id: string, allow: boolean, opts?: any) => Promise<any>;
    execKill: (exec_id: string) => Promise<any>;
  };
  autostart: {
    get: () => Promise<boolean>;
    set: (enable: boolean) => Promise<boolean>;
  };
  openclaw: {
    status: () => Promise<{ connected: boolean }>;
    channels: () => Promise<any[]>;
    agents: () => Promise<any[]>;
    send: (channelId: string, content: string) => Promise<any>;
    connect: () => Promise<{ connected: boolean }>;
    disconnect: () => Promise<{ connected: boolean }>;
  };
  notification: (title: string, body: string) => Promise<boolean>;
  on: (channel: string, cb: (msg: any) => void) => () => void;
}

declare global {
  interface Window {
    OMNI: OmniElectronApi;
  }
}

export {};
