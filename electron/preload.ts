// Preload script — exposes a tiny, typed bridge to the renderer via contextBridge.
// The renderer sees `window.OMNI.daemon.*`, `window.OMNI.jsonrpc.*`, etc.

import { contextBridge, ipcRenderer } from 'electron';

const api = {
  daemon: {
    status: () => ipcRenderer.invoke('daemon:status'),
  },
  jsonrpc: {
    call: (method: string, params: any) =>
      ipcRenderer.invoke('jsonrpc:call', method, params),
  },
  shell: {
    openExternal: (url: string) => ipcRenderer.invoke('shell:openExternal', url),
  },
  dialog: {
    openWorkspace: () => ipcRenderer.invoke('dialog:openWorkspace'),
  },
  agent: {
    approvalDecide: (id: string, allow: boolean, opts: any = {}) =>
      ipcRenderer.invoke('agent:approval:decide', id, allow, opts),
    execKill: (exec_id: string) => ipcRenderer.invoke('agent:exec:kill', exec_id),
  },
  autostart: {
    get: () => ipcRenderer.invoke('autostart:get'),
    set: (enable: boolean) => ipcRenderer.invoke('autostart:set', enable),
  },
  openclaw: {
    status: () => ipcRenderer.invoke('openclaw:status'),
    channels: () => ipcRenderer.invoke('openclaw:channels'),
    agents: () => ipcRenderer.invoke('openclaw:agents'),
    send: (channelId: string, content: string) =>
      ipcRenderer.invoke('openclaw:send', channelId, content),
    connect: () => ipcRenderer.invoke('openclaw:connect'),
    disconnect: () => ipcRenderer.invoke('openclaw:disconnect'),
  },
  notification: (title: string, body: string) =>
    ipcRenderer.invoke('notify', title, body),
  on: (channel: string, cb: (msg: any) => void) => {
    const handler = (_e: any, payload: any) => cb(payload);
    ipcRenderer.on(channel, handler);
    return () => ipcRenderer.removeListener(channel, handler);
  },
};

contextBridge.exposeInMainWorld('OMNI', api);

export type OmniApi = typeof api;
