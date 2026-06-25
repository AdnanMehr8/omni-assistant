// Zustand store for the Omni Assistant frontend.
//
// One store powers both the Chat tab (Codex-style) and the Code tab
// (VSCode-style workbench). Splitting the store here is intentional —
// both tabs share thread state, approvals, and exec events.

import { create } from 'zustand';
import type {
  AgentMessage, Approval, ChatMessage, EditorTab, ExecEvent,
  FileEntry, Mode, ModeInfo, PanelTab, RunningExec, SidebarView,
  Skill, TerminalSession, Thread, ToolCall,
} from '../types';
import { api } from '../api';

interface PendingApproval extends Approval {
  _rendered?: boolean;
}

// ── OpenClaw types (local to the store) ──────────────────────────────────

interface OpenClawChannel {
  id: string;
  name: string;
  kind: string;
  status: string;
}

interface OpenClawAgent {
  id: string;
  name: string;
  capabilities: string[];
  status: string;
}

interface OpenClawMessage {
  id: string;
  channel_id: string;
  role: string;
  content: string;
  sender?: string;
  ts: number;
}

interface OpenClawState {
  connected: boolean;
  channels: OpenClawChannel[];
  agents: OpenClawAgent[];
  messages: OpenClawMessage[];
  routingMode: 'omni' | 'openclaw' | 'auto';
}

interface StoreState {
  // ---- Threads / chat ----
  threads: Thread[];
  activeThreadId: string | null;
  messages: AgentMessage[];           // active thread's messages
  streamingMessage: { id: string; provider?: string; text: string } | null;
  pendingMessages: ChatMessage[];     // legacy local chat state for the simple ChatPanel
  mode: Mode;
  model: string | null;
  modes: ModeInfo[];

  // ---- Approvals ----
  pendingApprovals: PendingApproval[];
  approvalRules: any[];

  // ---- Tool calls / cells ----
  toolCalls: ToolCall[];
  execEvents: ExecEvent[];
  runningExecs: RunningExec[];

  // ---- Skills ----
  skills: Skill[];

  // ---- Workspace ----
  trustedRoot: string;
  activeFilePath: string | null;
  fileTree: FileEntry | null;
  openTabs: EditorTab[];
  activeTabId: string | null;
  sidebarView: SidebarView;
  sidebarVisible: boolean;
  auxiliaryVisible: boolean;
  panelVisible: boolean;
  activePanelTab: PanelTab;
  terminals: TerminalSession[];
  activeTerminalId: string | null;
  diffPair: { left: string; right: string } | null;

  // ---- Theme / prefs ----
  theme: 'dark' | 'light';
  approvalPolicy: 'untrusted' | 'on-request' | 'on-failure' | 'never';

  // ---- OpenClaw ----
  openclaw: OpenClawState;

  // ---- actions ----
  loadInitial: () => Promise<void>;
  startNewThread: (name?: string, mode?: Mode) => Promise<Thread>;
  switchThread: (id: string) => Promise<void>;
  archiveThread: (id: string) => Promise<void>;
  deleteThread: (id: string) => Promise<void>;
  renameThread: (id: string, name: string) => Promise<void>;
  forkThread: (id: string, name?: string) => Promise<Thread>;
  setMode: (mode: Mode) => Promise<void>;
  appendUserMessage: (text: string) => AgentMessage;
  finalizeAssistantMessage: (id: string, provider?: string, tokens_in?: number, tokens_out?: number) => void;
  pushStreamChunk: (text: string, provider?: string) => void;
  pushApproval: (a: Approval) => void;
  resolveApproval: (id: string, allow: boolean, remember?: boolean) => Promise<void>;
  pushToolCall: (tc: ToolCall) => void;
  updateToolCall: (id: string, patch: Partial<ToolCall>) => void;
  pushExecEvent: (e: ExecEvent) => void;
  pushRunningExec: (r: RunningExec) => void;
  removeRunningExec: (exec_id: string) => void;
  refreshThreads: () => Promise<void>;
  refreshSkills: () => Promise<void>;
  refreshApprovals: () => Promise<void>;
  refreshFileTree: () => Promise<void>;
  openFile: (path: string) => Promise<void>;
  closeTab: (id: string) => void;
  setActiveTab: (id: string) => void;
  updateTabContent: (id: string, content: string) => void;
  saveActiveFile: () => Promise<void>;
  setSidebarView: (v: SidebarView) => void;
  toggleSidebar: () => void;
  toggleAuxiliary: () => void;
  togglePanel: () => void;
  setActivePanelTab: (t: PanelTab) => void;
  openTerminal: (cwd?: string) => Promise<TerminalSession>;
  closeTerminal: (id: string) => void;
  setActiveTerminal: (id: string) => void;
  setDiffPair: (p: { left: string; right: string } | null) => void;
  setTheme: (t: 'dark' | 'light') => void;
  setApprovalPolicy: (p: StoreState['approvalPolicy']) => void;

  // ---- legacy simple-chat bridge ----
  pushLegacyMessage: (m: ChatMessage) => void;
  updateLegacyMessage: (id: string, patch: Partial<ChatMessage>) => void;

  // ---- OpenClaw actions ----
  openclawConnect: () => Promise<void>;
  openclawDisconnect: () => Promise<void>;
  openclawSetRoutingMode: (mode: OpenClawState['routingMode']) => void;
  openclawPushMessage: (msg: OpenClawMessage) => void;
  openclawSetChannels: (channels: OpenClawChannel[]) => void;
  openclawSetAgents: (agents: OpenClawAgent[]) => void;
}

const upsert = <T extends { id: string }>(arr: T[], item: T): T[] => {
  const i = arr.findIndex(x => x.id === item.id);
  if (i < 0) return [...arr, item];
  const next = arr.slice();
  next[i] = item;
  return next;
};

export const useStore = create<StoreState>((set, get) => ({
  threads: [],
  activeThreadId: null,
  messages: [],
  streamingMessage: null,
  pendingMessages: [],
  mode: 'default',
  model: null,
  modes: [],

  pendingApprovals: [],
  approvalRules: [],

  toolCalls: [],
  execEvents: [],
  runningExecs: [],

  skills: [],

  trustedRoot: '.',
  activeFilePath: null,
  fileTree: null,
  openTabs: [],
  activeTabId: null,
  sidebarView: 'explorer',
  sidebarVisible: true,
  auxiliaryVisible: false,
  panelVisible: true,
  activePanelTab: 'terminal',
  terminals: [],
  activeTerminalId: null,
  diffPair: null,

  theme: 'dark',
  approvalPolicy: 'on-request',

  openclaw: {
    connected: false,
    channels: [],
    agents: [],
    messages: [],
    routingMode: 'auto',
  },

  async loadInitial() {
    try {
      const [status, threadsRes, skillsRes, modesRes] = await Promise.all([
        api.agentStatus(),
        api.threadList(false),
        api.skillList(),
        api.modeList(),
      ]);
      set({
        trustedRoot: status.trusted_root || '.',
        threads: threadsRes.threads || [],
        skills: skillsRes.skills || [],
        modes: modesRes.modes || [],
        activeThreadId:
          (threadsRes.threads || []).find((t: Thread) => !t.archived)?.id || null,
      });
      const id = get().activeThreadId;
      if (id) await get().switchThread(id);
      await get().refreshFileTree();
    } catch (e) {
      // Best-effort — daemon may not be running yet. UI will retry on first action.
      console.warn('loadInitial failed', e);
    }
  },

  async startNewThread(name = 'New thread', mode = 'default') {
    const t = await api.threadStart({ name, mode });
    await get().refreshThreads();
    await get().switchThread(t.id);
    return t;
  },

  async refreshThreads() {
    const { threads } = await api.threadList(true);
    set({ threads });
  },

  async switchThread(id) {
    const { messages } = await api.threadMessages(id);
    const t = get().threads.find(x => x.id === id);
    set({
      activeThreadId: id,
      messages,
      mode: (t?.mode as Mode) || 'default',
      streamingMessage: null,
      toolCalls: [],
    });
    // Try to start the fs watcher (no-op without watchdog).
    try { await api.watcherStart(id); } catch {}
  },

  async archiveThread(id) {
    await api.threadArchive(id, true);
    await get().refreshThreads();
    if (get().activeThreadId === id) {
      const next = get().threads.find(t => !t.archived);
      if (next) await get().switchThread(next.id);
    }
  },

  async deleteThread(id) {
    await api.threadDelete(id);
    await get().refreshThreads();
    if (get().activeThreadId === id) {
      const next = get().threads.find(t => !t.archived);
      if (next) await get().switchThread(next.id);
      else { set({ activeThreadId: null, messages: [] }); }
    }
  },

  async renameThread(id, name) {
    await api.threadRename(id, name);
    await get().refreshThreads();
  },

  async forkThread(id, name) {
    const t = await api.threadFork(id, name);
    await get().refreshThreads();
    await get().switchThread(t.id);
    return t;
  },

  async setMode(mode) {
    set({ mode });
    const id = get().activeThreadId;
    if (id) {
      try { await api.threadSetMode(id, mode); } catch {}
    }
  },

  appendUserMessage(text) {
    const id = (typeof crypto !== 'undefined' && (crypto as any).randomUUID)
      ? (crypto as any).randomUUID()
      : Math.random().toString(36).slice(2);
    const m: AgentMessage = {
      id, thread_id: get().activeThreadId || '', role: 'user', content: text, ts: Date.now() / 1000,
    };
    set(s => ({ messages: [...s.messages, m] }));
    // Persist asynchronously (best-effort).
    if (m.thread_id) {
      api.threadAppendMessage(m.thread_id, { role: 'user', content: text, message_id: id }).catch(() => {});
    }
    return m;
  },

  finalizeAssistantMessage(id, provider, tokens_in, tokens_out) {
    const id_ = get().activeThreadId;
    if (!id_) return;
    set(s => ({
      messages: s.messages.map(m => m.id === id ? {
        ...m,
        provider: provider ?? m.provider,
        tokens_in: tokens_in ?? m.tokens_in,
        tokens_out: tokens_out ?? m.tokens_out,
      } : m),
      streamingMessage: null,
    }));
    const m = get().messages.find(x => x.id === id);
    if (m) {
      api.threadAppendMessage(id_, {
        role: 'assistant', content: m.content, message_id: id,
        provider, tokens_in, tokens_out,
      }).catch(() => {});
    }
  },

  pushStreamChunk(text, provider) {
    const cur = get().streamingMessage;
    if (!cur) {
      const id = (typeof crypto !== 'undefined' && (crypto as any).randomUUID)
        ? (crypto as any).randomUUID() : Math.random().toString(36).slice(2);
      set({ streamingMessage: { id, provider, text } });
    } else {
      set({ streamingMessage: { ...cur, text: cur.text + text, provider: provider ?? cur.provider } });
    }
  },

  pushApproval(a) {
    set(s => ({ pendingApprovals: upsert(s.pendingApprovals, a as PendingApproval) }));
  },

  async resolveApproval(id, allow, remember = false) {
    try {
      const res = await api.approvalDecide(id, allow, { remember });
      set(s => ({
        pendingApprovals: s.pendingApprovals.filter(a => a.id !== id),
        approvalRules: res.decision === 'allow' ? s.approvalRules : s.approvalRules,
      }));
    } catch (e) {
      console.error('approval decide failed', e);
    }
  },

  pushToolCall(tc) {
    set(s => ({ toolCalls: upsert(s.toolCalls, tc) }));
  },

  updateToolCall(id, patch) {
    set(s => ({
      toolCalls: s.toolCalls.map(tc => tc.id === id ? { ...tc, ...patch } : tc),
    }));
  },

  pushExecEvent(e) {
    set(s => ({ execEvents: [...s.execEvents.slice(-499), e] }));
    if (e.kind === 'started' && e.exec_id) {
      set(s => ({
        runningExecs: upsert(s.runningExecs, {
          exec_id: e.exec_id, pid: e.pid || 0,
          command: e.command || '', cwd: e.cwd || '',
          started_at: Date.now() / 1000,
        }),
      }));
    } else if (e.kind === 'done' || e.kind === 'error') {
      set(s => ({
        runningExecs: s.runningExecs.filter(r => r.exec_id !== e.exec_id),
      }));
    }
  },

  pushRunningExec(r) { set(s => ({ runningExecs: upsert(s.runningExecs, r) })); },
  removeRunningExec(id) { set(s => ({ runningExecs: s.runningExecs.filter(r => r.exec_id !== id) })); },

  async refreshSkills() {
    const { skills } = await api.skillList();
    set({ skills });
  },

  async refreshApprovals() {
    const [pending, rules] = await Promise.all([api.approvalPending(), api.approvalRules()]);
    set({ pendingApprovals: pending.pending || [], approvalRules: rules.rules || [] });
  },

  async refreshFileTree() {
    try {
      const tree = await api.fsList({ max_depth: 6 });
      set({ fileTree: tree });
    } catch {}
  },

  async openFile(path) {
    const id = path;
    const existing = get().openTabs.find(t => t.id === id);
    if (existing) {
      set({ activeTabId: id, activeFilePath: path });
      return;
    }
    const out = await api.fsRead(path);
    if (out.is_binary) {
      alert(`Cannot open binary file: ${path}`);
      return;
    }
    const tab: EditorTab = {
      id, path, title: path.split('/').pop() || path,
      language: detectLanguage(path), dirty: false,
      content: out.content || '',
    };
    set(s => ({
      openTabs: [...s.openTabs, tab],
      activeTabId: id,
      activeFilePath: path,
    }));
  },

  closeTab(id) {
    set(s => {
      const next = s.openTabs.filter(t => t.id !== id);
      const active = s.activeTabId === id
        ? (next.length ? next[next.length - 1].id : null)
        : s.activeTabId;
      return {
        openTabs: next,
        activeTabId: active,
        activeFilePath: active ? s.openTabs.find(t => t.id === active)?.path || null : null,
      };
    });
  },

  setActiveTab(id) {
    const t = get().openTabs.find(x => x.id === id);
    set({ activeTabId: id, activeFilePath: t?.path || null });
  },

  updateTabContent(id, content) {
    set(s => ({
      openTabs: s.openTabs.map(t => t.id === id ? { ...t, content, dirty: true } : t),
    }));
  },

  async saveActiveFile() {
    const id = get().activeTabId;
    if (!id) return;
    const tab = get().openTabs.find(t => t.id === id);
    if (!tab) return;
    try {
      await api.fsWrite(tab.path, tab.content);
      set(s => ({
        openTabs: s.openTabs.map(t => t.id === id ? { ...t, dirty: false } : t),
      }));
    } catch (e: any) {
      alert('Save failed: ' + e.message);
    }
  },

  setSidebarView(v) { set({ sidebarView: v, sidebarVisible: true }); },
  toggleSidebar() { set(s => ({ sidebarVisible: !s.sidebarVisible })); },
  toggleAuxiliary() { set(s => ({ auxiliaryVisible: !s.auxiliaryVisible })); },
  togglePanel() { set(s => ({ panelVisible: !s.panelVisible })); },
  setActivePanelTab(t) { set({ activePanelTab: t, panelVisible: true }); },

  async openTerminal(cwd) {
    const sess: TerminalSession = {
      id: 'term-' + Math.random().toString(36).slice(2, 8),
      title: 'bash',
      cwd: cwd || get().trustedRoot,
    };
    set(s => ({
      terminals: [...s.terminals, sess],
      activeTerminalId: sess.id,
      panelVisible: true,
      activePanelTab: 'terminal',
    }));
    return sess;
  },

  closeTerminal(id) {
    set(s => {
      const next = s.terminals.filter(t => t.id !== id);
      const active = s.activeTerminalId === id
        ? (next.length ? next[next.length - 1].id : null)
        : s.activeTerminalId;
      return { terminals: next, activeTerminalId: active };
    });
  },

  setActiveTerminal(id) { set({ activeTerminalId: id }); },
  setDiffPair(p) { set({ diffPair: p }); },
  setTheme(t) { set({ theme: t }); },
  setApprovalPolicy(p) { set({ approvalPolicy: p }); },

  pushLegacyMessage(m) {
    set(s => ({ pendingMessages: [...s.pendingMessages, m] }));
  },
  updateLegacyMessage(id, patch) {
    set(s => ({
      pendingMessages: s.pendingMessages.map(m => m.id === id ? { ...m, ...patch } : m),
    }));
  },

  // ── OpenClaw actions ─────────────────────────────────────────────────

  async openclawConnect() {
    const win = window as any;
    if (win.OMNI?.openclaw?.connect) {
      try {
        await win.OMNI.openclaw.connect();
        set(s => ({ openclaw: { ...s.openclaw, connected: true } }));
      } catch {}
    }
  },

  async openclawDisconnect() {
    const win = window as any;
    if (win.OMNI?.openclaw?.disconnect) {
      try {
        await win.OMNI.openclaw.disconnect();
        set(s => ({ openclaw: { ...s.openclaw, connected: false } }));
      } catch {}
    }
  },

  openclawSetRoutingMode(mode) {
    set(s => ({ openclaw: { ...s.openclaw, routingMode: mode } }));
  },

  openclawPushMessage(msg) {
    set(s => ({
      openclaw: {
        ...s.openclaw,
        messages: [...s.openclaw.messages, msg],
      },
    }));
  },

  openclawSetChannels(channels) {
    set(s => ({
      openclaw: { ...s.openclaw, channels },
    }));
  },

  openclawSetAgents(agents) {
    set(s => ({
      openclaw: { ...s.openclaw, agents },
    }));
  },
}));

function detectLanguage(path: string): string {
  const ext = path.split('.').pop()?.toLowerCase() || '';
  const map: Record<string, string> = {
    ts: 'typescript', tsx: 'typescript', js: 'javascript', jsx: 'javascript',
    py: 'python', rb: 'ruby', rs: 'rust', go: 'go', java: 'java',
    c: 'c', h: 'c', cpp: 'cpp', hpp: 'cpp', cs: 'csharp',
    html: 'html', css: 'css', scss: 'scss', less: 'less',
    json: 'json', yaml: 'yaml', yml: 'yaml', toml: 'ini',
    md: 'markdown', sh: 'shell', bash: 'shell', sql: 'sql',
    xml: 'xml', vue: 'html', svelte: 'html',
  };
  return map[ext] || 'plaintext';
}
