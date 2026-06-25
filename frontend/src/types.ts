// Shared types for the agent runtime + chat + code tabs.

export type Tab = 'chat' | 'code' | 'design' | 'jobs' | 'robotics' | 'crypto' | 'settings';

export type Mode = 'default' | 'execute' | 'plan' | 'pair_programming';

export type Theme = 'dark' | 'light' | 'auto';

// ---- Threads / messages --------------------------------------------------

export interface Thread {
  id: string;
  name: string;
  cwd: string;
  mode: Mode;
  model: string | null;
  created_at: number;
  updated_at: number;
  archived: boolean;
  parent_id: string | null;
}

export interface AgentMessage {
  id: string;
  thread_id: string;
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  tool_name?: string | null;
  tool_payload?: any;
  provider?: string | null;
  tokens_in?: number | null;
  tokens_out?: number | null;
  ts: number;
}

// ---- Chat cell rendering -------------------------------------------------

export type ChatCell =
  | { kind: 'message'; message: AgentMessage }
  | { kind: 'tool'; tool: ToolCall }
  | { kind: 'approval'; approval: Approval }
  | { kind: 'streaming'; message_id: string; provider?: string; text: string }
  | { kind: 'system'; text: string };

export interface ToolCall {
  id: string;
  name: 'exec' | 'fs_read' | 'fs_write' | 'fs_apply_patch' | 'fs_search' | 'fuzzy';
  input: any;
  output?: any;
  error?: string;
  ts: number;
}

// ---- Approvals -----------------------------------------------------------

export type ApprovalKind = 'exec' | 'patch' | 'mcp' | 'permissions';

export interface Approval {
  id: string;
  kind: ApprovalKind;
  payload: any;
  decision: 'pending' | 'allow' | 'deny';
  decided_by?: string | null;
  reason?: string | null;
  created_at: number;
  decided_at?: number | null;
}

export interface ApprovalRule {
  id: string;
  kind: ApprovalKind;
  pattern: string;
  decision: 'allow' | 'deny';
  scope: string;
  created_at: number;
}

// ---- Filesystem ----------------------------------------------------------

export interface FileEntry {
  path: string;
  kind: 'file' | 'directory';
  size: number;
  mtime: number;
  children?: FileEntry[];
}

export interface FuzzyMatch {
  path: string;
  score: number;
  indices: number[];
}

export interface SearchHit {
  path: string;
  line: number;
  column: number;
  snippet: string;
}

// ---- Exec / shell --------------------------------------------------------

export interface ExecEvent {
  kind: 'started' | 'chunk' | 'done' | 'error' | 'pending_approval' | 'kill';
  exec_id: string;
  pid?: number;
  command?: string;
  cwd?: string;
  stream?: 'stdout' | 'stderr';
  data?: string;
  exit?: number;
  approval_id?: string;
  error?: string;
}

export interface RunningExec {
  exec_id: string;
  pid: number;
  command: string;
  cwd: string;
  started_at: number;
  thread_id?: string;
  approval_id?: string;
}

// ---- Skills / modes ------------------------------------------------------

export interface Skill {
  name: string;
  description: string;
  body: string;
  source: 'builtin' | 'user';
}

export interface ModeInfo {
  key: Mode;
  label: string;
  description: string;
  system_prompt: string;
}

// ---- Slash commands ------------------------------------------------------

export interface SlashCommandSpec {
  id: string;                   // e.g. 'new', 'plan', 'model'
  label: string;                // shown in popup
  description: string;          // shown in popup
  category?: string;            // for grouping in the popup
  hint?: string;                // inline placeholder
  run: (ctx: SlashContext) => void | Promise<void>;
}

export interface SlashContext {
  composerText: string;
  args: string;
  setComposer: (s: string) => void;
  submit: (text: string) => void;
  // store actions — see frontend/src/shared/store.ts
  store: any;
  api: any;
  ws: any;
}

// ---- Workbench (Code tab) ----------------------------------------------

export interface EditorTab {
  id: string;
  path: string;
  title: string;
  language: string;
  dirty: boolean;
  content: string;
}

export type SidebarView =
  | 'explorer' | 'search' | 'scm' | 'debug' | 'extensions'
  | 'chat' | 'settings' | 'agents';

export type PanelTab = 'terminal' | 'output' | 'problems' | 'debug-console';

export interface TerminalSession {
  id: string;
  title: string;
  cwd: string;
  exec_id?: string;
}

// ---- Provider / chat status ---------------------------------------------

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  ts: number;
  provider?: string;
  tokens_in?: number;
  tokens_out?: number;
  latency_ms?: number;
  memory_count?: number;
  feedback?: 'positive' | 'negative' | 'none';
}

export interface ProviderStatus {
  name: string;
  key: string;
  configured: boolean;
  available: number;
  capacity: number;
  breaker: string;
  health?: string;
}

export interface Job {
  id: string;
  name: string;
  task: string;
  cron: string | null;
  interval_sec?: number | null;
  interval_s?: number | null;
  params: Record<string, any>;
  status: string;
  last_run_ts: number | null;
  last_result: string | null;
  created_at: number;
}

export interface MissionPlan {
  raw: string;
  subtasks: Array<{ type: string; target: string | null; action: string | null; notes: string }>;
  confidence: number;
  needs_clarification: boolean;
  clarification: string;
}

export interface Exploit {
  id: string;
  chain: string;
  protocol: string;
  date: string;
  root_cause: string;
  attacker: string;
  tx_hash: string;
  postmortem_url: string;
  summary: string;
}

export interface ContractReport {
  findings: Array<{ rule: string; severity: string; line: number; description: string; suggestion: string }>;
  risk_score: number;
  summary: string;
}

export interface TokenSafetyReport {
  checks: Record<string, { passed: boolean; detail: string }>;
  score: number;
  band: 'safe' | 'caution' | 'risky';
}
