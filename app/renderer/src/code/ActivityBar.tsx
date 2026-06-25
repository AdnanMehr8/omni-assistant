// Activity bar (vertical icon strip on the left of the workbench).
// Mirrors VSCode's ActivitybarPart + PaneCompositeBar pattern.

import React from 'react';
import { Files, Search, GitBranch, Bug, Puzzle, MessageSquare, Settings as SettingsIcon } from 'lucide-react';
import { useStore } from '../shared/store';
import type { SidebarView } from '../types';

const VIEWS: Array<{ key: SidebarView; label: string; Icon: React.ComponentType<{ size?: number }> }> = [
  { key: 'explorer',   label: 'Explorer',   Icon: Files },
  { key: 'search',     label: 'Search',     Icon: Search },
  { key: 'scm',        label: 'Source Control', Icon: GitBranch },
  { key: 'debug',      label: 'Run & Debug', Icon: Bug },
  { key: 'extensions', label: 'Extensions', Icon: Puzzle },
  { key: 'chat',       label: 'Chat',       Icon: MessageSquare },
  { key: 'agents',     label: 'Agents',     Icon: SettingsIcon },
  { key: 'settings',   label: 'Settings',   Icon: SettingsIcon },
];

export function ActivityBar() {
  const active = useStore(s => s.sidebarView);
  const setView = useStore(s => s.setSidebarView);
  const toggle = useStore(s => s.toggleSidebar);

  return (
    <div className="activity-bar">
      {VIEWS.map(({ key, label, Icon }) => (
        <button
          key={key}
          className={`activity-bar-item ${active === key ? 'active' : ''}`}
          title={label}
          onClick={() => setView(key)}
        >
          <Icon size={20} />
        </button>
      ))}
      <div className="spacer" style={{ flex: 1 }} />
      <button className="activity-bar-item" title="Toggle sidebar (Ctrl+B)" onClick={toggle}>
        <SettingsIcon size={16} />
      </button>
    </div>
  );
}
