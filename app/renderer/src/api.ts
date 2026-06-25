// Thin HTTP client for the OMNI daemon. Uses Vite proxy in dev (so URLs are
// relative), or the daemon's host/port in production (when bundled with Electron).

const BASE = ''; // same-origin in dev; the daemon URL in production is set by the host

async function jsonFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!r.ok) {
    const body = await r.text();
    throw new Error(`HTTP ${r.status}: ${body.slice(0, 200)}`);
  }
  return r.json() as Promise<T>;
}

export const api = {
  // --- Chat ---
  chat: (messages: any[], opts: any = {}) =>
    jsonFetch('/v1/chat', { method: 'POST', body: JSON.stringify({ messages, ...opts }) }),
  feedback: (message_id: string, positive: boolean) =>
    jsonFetch('/feedback', { method: 'POST', body: JSON.stringify({ message_id, positive }) }),

  // --- Health / status ---
  health: () => jsonFetch<any>('/health'),

  // --- Jobs ---
  jobsList: () => jsonFetch<{ jobs: any[] }>('/jobs'),
  jobCreate: (body: any) =>
    jsonFetch<any>('/jobs', { method: 'POST', body: JSON.stringify(body) }),
  jobCancel: (id: string) => jsonFetch<any>(`/jobs/${id}`, { method: 'DELETE' }),
  jobGet: (id: string) => jsonFetch<any>(`/jobs/${id}`),

  // --- Robotics ---
  robotParse: (text: string) =>
    jsonFetch<any>('/robot/parse', { method: 'POST', body: JSON.stringify({ text }) }),
  robotRun: (text: string, sim = true) =>
    jsonFetch<any>('/robot/run', { method: 'POST', body: JSON.stringify({ text, sim }) }),
  robotFk: (arm: string, joints: number[]) =>
    jsonFetch<any>('/robot/fk', { method: 'POST', body: JSON.stringify({ arm, joints }) }),
  robotIk: (arm: string, target: number[], initial?: number[]) =>
    jsonFetch<any>('/robot/ik', { method: 'POST', body: JSON.stringify({ arm, target, initial }) }),
  robotPlan: (from: number[], to: number[], algo = 'astar') =>
    jsonFetch<any>('/robot/plan', { method: 'POST', body: JSON.stringify({ from, to, algo }) }),

  // --- Crypto ---
  exploits: (q: { root_cause?: string; protocol?: string; chain?: string } = {}) => {
    const params = new URLSearchParams();
    Object.entries(q).forEach(([k, v]) => v && params.set(k, String(v)));
    return jsonFetch<{ items: any[] }>('/crypto/exploits?' + params.toString());
  },
  scan: (source: string) =>
    jsonFetch<any>('/crypto/scan', { method: 'POST', body: JSON.stringify({ source }) }),
  defiIloss: (ratio: number) =>
    jsonFetch<any>(`/crypto/defi/iloss?ratio=${ratio}`),
  defiTvl: (protocol: string) =>
    jsonFetch<any>(`/crypto/defi/tvl?protocol=${encodeURIComponent(protocol)}`),
  tokenSafety: (mint_info: any) =>
    jsonFetch<any>('/crypto/token-safety', { method: 'POST', body: JSON.stringify(mint_info) }),
  primitivesRecommend: (task: string) =>
    jsonFetch<any>(`/crypto/primitives?task=${encodeURIComponent(task)}`),

  // -----------------------------------------------------------------
  // Agent runtime (Codex-style chat + VSCode-style code)
  // -----------------------------------------------------------------

  fsRoot: () => jsonFetch<{ root: string }>('/v1/agent/fs/root'),
  fsList: (body: any = {}) =>
    jsonFetch<any>('/v1/agent/fs/list', { method: 'POST', body: JSON.stringify(body) }),
  fsRead: (path: string) =>
    jsonFetch<any>('/v1/agent/fs/read', { method: 'POST', body: JSON.stringify({ path }) }),
  fsWrite: (path: string, content: string) =>
    jsonFetch<any>('/v1/agent/fs/write', {
      method: 'POST',
      body: JSON.stringify({ path, content }),
    }),
  fsApplyPatch: (path: string, unified_diff: string) =>
    jsonFetch<any>('/v1/agent/fs/apply_patch', {
      method: 'POST',
      body: JSON.stringify({ path, unified_diff }),
    }),
  fsSearch: (body: any) =>
    jsonFetch<any>('/v1/agent/fs/search', { method: 'POST', body: JSON.stringify(body) }),
  fsFuzzy: (query: string, k = 20) =>
    jsonFetch<any>('/v1/agent/fs/fuzzy', {
      method: 'POST',
      body: JSON.stringify({ query, k }),
    }),

  exec: (body: any) =>
    jsonFetch<any>('/v1/agent/exec', { method: 'POST', body: JSON.stringify(body) }),
  execKill: (exec_id: string) =>
    jsonFetch<any>('/v1/agent/exec/kill', {
      method: 'POST', body: JSON.stringify({ exec_id }),
    }),
  execList: () => jsonFetch<{ running: any[] }>('/v1/agent/exec/running'),

  approvalRequest: (kind: string, payload: any) =>
    jsonFetch<any>('/v1/agent/approval/request', {
      method: 'POST', body: JSON.stringify({ kind, payload }),
    }),
  approvalDecide: (approval_id: string, allow: boolean, opts: { reason?: string; remember?: boolean } = {}) =>
    jsonFetch<any>('/v1/agent/approval/decide', {
      method: 'POST',
      body: JSON.stringify({ approval_id, allow, ...opts }),
    }),
  approvalPending: (kind?: string) =>
    jsonFetch<{ pending: any[] }>('/v1/agent/approval/pending' + (kind ? `?kind=${kind}` : '')),
  approvalRules: () => jsonFetch<{ rules: any[] }>('/v1/agent/approval/rules'),

  threadStart: (body: any = {}) =>
    jsonFetch<any>('/v1/agent/thread/start', { method: 'POST', body: JSON.stringify(body) }),
  threadList: (include_archived = false) =>
    jsonFetch<{ threads: any[] }>(`/v1/agent/thread/list?include_archived=${include_archived}`),
  threadGet: (id: string) =>
    jsonFetch<any>(`/v1/agent/thread/${id}`),
  threadRename: (id: string, name: string) =>
    jsonFetch<any>(`/v1/agent/thread/${id}/rename`, {
      method: 'POST', body: JSON.stringify({ name }),
    }),
  threadSetMode: (id: string, mode: string) =>
    jsonFetch<any>(`/v1/agent/thread/${id}/mode`, {
      method: 'POST', body: JSON.stringify({ mode }),
    }),
  threadArchive: (id: string, archived = true) =>
    jsonFetch<any>(`/v1/agent/thread/${id}/archive`, {
      method: 'POST', body: JSON.stringify({ archived }),
    }),
  threadDelete: (id: string) =>
    jsonFetch<any>(`/v1/agent/thread/${id}`, { method: 'DELETE' }),
  threadFork: (id: string, name?: string) =>
    jsonFetch<any>(`/v1/agent/thread/${id}/fork`, {
      method: 'POST', body: JSON.stringify({ name }),
    }),
  threadMessages: (id: string) =>
    jsonFetch<{ messages: any[] }>(`/v1/agent/thread/${id}/messages`),
  threadAppendMessage: (id: string, body: any) =>
    jsonFetch<any>(`/v1/agent/thread/${id}/messages`, {
      method: 'POST', body: JSON.stringify(body),
    }),

  skillList: () => jsonFetch<{ skills: any[] }>('/v1/agent/skill/list'),
  skillGet: (name: string) => jsonFetch<any>(`/v1/agent/skill/${name}`),
  skillInstall: (path: string) =>
    jsonFetch<any>('/v1/agent/skill/install', { method: 'POST', body: JSON.stringify({ path }) }),

  modeList: () => jsonFetch<{ modes: any[] }>('/v1/agent/mode/list'),

  watcherStart: (thread_id: string) =>
    jsonFetch<any>('/v1/agent/watch/start', { method: 'POST', body: JSON.stringify({ thread_id }) }),
  watcherStop: () => jsonFetch<any>('/v1/agent/watch/stop', { method: 'POST' }),
  agentStatus: () => jsonFetch<any>('/v1/agent/status'),
};
