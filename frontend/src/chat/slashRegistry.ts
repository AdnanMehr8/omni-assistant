// Slash command registry for the Chat tab (Codex-style).
//
// Mirrors the registry in `codex-main/codex-rs/tui/src/slash_command.rs`.
// Each command knows how to render in the popup and how to execute given
// the current composer text + the shared store.

import type { SlashCommandSpec, SlashContext } from '../../types';

export const CATEGORIES = ['Thread', 'Mode', 'Model', 'Tools', 'Skills', 'MCP', 'Hooks', 'Plugins', 'UI', 'Help'];

// -------------------- helpers ----------------------

function isSlash(c: SlashContext, name: string): boolean {
  return c.composerText.trim() === '/' + name;
}

function parseArgs(text: string): { cmd: string; args: string } {
  const m = text.trim().match(/^\/(\S+)\s*([\s\S]*)$/);
  if (!m) return { cmd: '', args: '' };
  return { cmd: m[1], args: m[2] };
}

// -------------------- registry --------------------

export const SLASH_COMMANDS: SlashCommandSpec[] = [
  // ---- Thread ----
  { id: 'new', label: '/new', description: 'Start a new thread', category: 'Thread',
    run: async (c) => { await c.store.startNewThread(); c.setComposer(''); } },
  { id: 'resume', label: '/resume', description: 'Pick a previous thread to resume', category: 'Thread',
    run: (c) => { c.setComposer('/resume '); } },
  { id: 'fork', label: '/fork', description: 'Fork the current thread', category: 'Thread',
    run: async (c) => { await c.store.forkThread(c.store.activeThreadId || ''); } },
  { id: 'archive', label: '/archive', description: 'Archive the current thread', category: 'Thread',
    run: async (c) => { if (c.store.activeThreadId) await c.store.archiveThread(c.store.activeThreadId); } },
  { id: 'delete', label: '/delete', description: 'Delete the current thread', category: 'Thread',
    run: async (c) => {
      if (!c.store.activeThreadId) return;
      if (!confirm('Delete this thread? This cannot be undone.')) return;
      await c.store.deleteThread(c.store.activeThreadId);
    } },
  { id: 'rename', label: '/rename <name>', description: 'Rename the current thread', category: 'Thread',
    run: async (c) => { const a = parseArgs(c.composerText).args; if (a && c.store.activeThreadId) await c.store.renameThread(c.store.activeThreadId, a); } },
  { id: 'list', label: '/list', description: 'List all threads', category: 'Thread',
    run: (c) => { c.setComposer('List threads:\n' + c.store.threads.map((t: any) => `- ${t.name} [${t.mode}]`).join('\n')); } },

  // ---- Mode ----
  { id: 'mode', label: '/mode <default|execute|plan|pair>', description: 'Switch collaboration mode', category: 'Mode',
    run: async (c) => {
      const a = parseArgs(c.composerText).args.trim();
      const valid = ['default', 'execute', 'plan', 'pair_programming'];
      const map: Record<string, any> = { default: 'default', execute: 'execute', plan: 'plan', pair: 'pair_programming' };
      const m = map[a] || a;
      if (!valid.includes(m)) { c.setComposer(`Unknown mode. Try one of: ${valid.join(', ')}`); return; }
      await c.store.setMode(m);
      c.setComposer('');
    } },
  { id: 'plan', label: '/plan', description: 'Switch to Plan mode', category: 'Mode',
    run: async (c) => { await c.store.setMode('plan'); c.setComposer(''); } },
  { id: 'execute', label: '/execute', description: 'Switch to Execute mode', category: 'Mode',
    run: async (c) => { await c.store.setMode('execute'); c.setComposer(''); } },
  { id: 'pair', label: '/pair', description: 'Switch to Pair Programming mode', category: 'Mode',
    run: async (c) => { await c.store.setMode('pair_programming'); c.setComposer(''); } },

  // ---- Model ----
  { id: 'model', label: '/model', description: 'Pick a model', category: 'Model',
    run: (c) => { c.setComposer('/model '); } },

  // ---- Tools / actions ----
  { id: 'compact', label: '/compact', description: 'Compact the conversation context', category: 'Tools',
    run: (c) => { c.submit('Please summarise the conversation so far in <300 words and keep the key facts.'); } },
  { id: 'clear', label: '/clear', description: 'Clear the chat history', category: 'Tools',
    run: (c) => { c.setComposer(''); } },
  { id: 'copy', label: '/copy', description: 'Copy the last assistant reply to clipboard', category: 'Tools',
    run: (c) => {
      const last = [...c.store.messages].reverse().find((m: any) => m.role === 'assistant');
      if (last?.content) navigator.clipboard?.writeText(last.content);
    } },
  { id: 'diff', label: '/diff', description: 'Open the latest file diff in the Code tab', category: 'Tools',
    run: (c) => {
      const tool = [...c.store.toolCalls].reverse().find((t: any) => t.name === 'fs_apply_patch');
      if (!tool) return;
      c.store.setDiffPair({ left: tool.input?.path || '', right: tool.input?.path || '' });
    } },
  { id: 'raw', label: '/raw', description: 'Show the raw last assistant reply', category: 'Tools',
    run: (c) => {
      const last = [...c.store.messages].reverse().find((m: any) => m.role === 'assistant');
      if (last) c.setComposer(last.content);
    } },
  { id: 'mention', label: '/mention', description: 'Toggle @-mentions picker', category: 'Tools',
    run: (c) => { c.setComposer('@'); } },

  // ---- Skills ----
  { id: 'skills', label: '/skills', description: 'Browse / enable skills', category: 'Skills',
    run: (c) => {
      const list = c.store.skills.map((s: any) => `- ${s.name} — ${s.description}`).join('\n');
      c.setComposer('Skills:\n' + (list || '(none)'));
    } },
  ...[],  // dynamic skill commands get injected at runtime — see injectSkillCommands()

  // ---- MCP ----
  { id: 'mcp', label: '/mcp', description: 'Manage MCP servers (list/add/reauth)', category: 'MCP',
    run: (c) => { c.setComposer('MCP servers (placeholder): add via JSON-RPC agent/mcp_add.'); } },

  // ---- Hooks ----
  { id: 'hooks', label: '/hooks', description: 'List registered hooks', category: 'Hooks',
    run: (c) => { c.setComposer('Hooks (placeholder): none registered yet.'); } },

  // ---- Plugins ----
  { id: 'plugins', label: '/plugins', description: 'Open the plugin marketplace', category: 'Plugins',
    run: (c) => { c.setComposer('Plugin marketplace (placeholder): no plugins installed.'); } },

  // ---- UI ----
  { id: 'theme', label: '/theme <dark|light>', description: 'Switch UI theme', category: 'UI',
    run: (c) => {
      const a = parseArgs(c.composerText).args.trim();
      if (a === 'dark' || a === 'light') c.store.setTheme(a);
      else c.setComposer('Theme is: ' + c.store.theme);
    } },
  { id: 'statusline', label: '/statusline', description: 'Configure the status-line widgets', category: 'UI',
    run: (c) => { c.setComposer('Statusline: provider · tokens · cwd · mode · branch'); } },
  { id: 'status', label: '/status', description: 'Show session status', category: 'UI',
    run: (c) => {
      const s = c.store;
      const t = s.threads.find((x: any) => x.id === s.activeThreadId);
      c.setComposer(
        `Active thread: ${t?.name || '(none)'}\n` +
        `Mode: ${s.mode}\n` +
        `CWD: ${t?.cwd || s.trustedRoot}\n` +
        `Messages: ${s.messages.length}\n` +
        `Pending approvals: ${s.pendingApprovals.length}\n` +
        `Running execs: ${s.runningExecs.length}`
      );
    } },
  { id: 'usage', label: '/usage', description: 'Show token usage + rate limits', category: 'UI',
    run: (c) => { c.setComposer('Token usage (placeholder): tracked per-message in the meta line.'); } },

  // ---- Help ----
  { id: 'help', label: '/help', description: 'Show all slash commands', category: 'Help',
    run: (c) => {
      const groups: Record<string, string[]> = {};
      for (const cmd of c.store._slashRegistry || SLASH_COMMANDS) {
        const cat = cmd.category || 'Other';
        groups[cat] ||= [];
        groups[cat].push(`${cmd.label} — ${cmd.description}`);
      }
      const out = Object.entries(groups).map(([cat, items]) => `## ${cat}\n${items.join('\n')}`).join('\n\n');
      c.setComposer(out || 'No commands registered.');
    } },
  { id: 'feedback', label: '/feedback', description: 'Send feedback about OMNI', category: 'Help',
    run: (c) => { c.setComposer('Feedback: open an issue at https://example.com/omni/issues'); } },
  { id: 'quit', label: '/quit', description: 'Quit the desktop app', category: 'Help',
    run: () => {
      if (window.OMNI) window.close();
    } },
];

// One-shot helper that injects /<skill-name> commands for every loaded skill.
export function buildRuntimeRegistry(skills: { name: string; description: string }[]): SlashCommandSpec[] {
  const skillCommands: SlashCommandSpec[] = skills.map(s => ({
    id: 'skill:' + s.name,
    label: '/' + s.name,
    description: s.description || 'Skill',
    category: 'Skills',
    run: (c) => { c.setComposer(`/${s.name} `); },
  }));
  return [...SLASH_COMMANDS, ...skillCommands];
}

// Fuzzy filter for the popup.
export function filterCommands(query: string, registry: SlashCommandSpec[]): SlashCommandSpec[] {
  if (!query) return registry;
  const q = query.toLowerCase().replace(/^\//, '');
  return registry
    .map(cmd => {
      const label = cmd.label.replace(/^\//, '').toLowerCase();
      const desc = cmd.description.toLowerCase();
      let score = 0;
      if (label.startsWith(q)) score += 100;
      if (label.includes(q)) score += 50;
      if (desc.includes(q)) score += 10;
      const indices: number[] = [];
      let i = 0;
      for (const ch of label) {
        if (i < q.length && ch === q[i]) { indices.push(i); i++; }
      }
      return { cmd, score, indices };
    })
    .filter(x => x.score > 0)
    .sort((a, b) => b.score - a.score)
    .map(x => x.cmd);
}
