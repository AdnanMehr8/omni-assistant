// Sidebar — hosts one ViewPane at a time (Explorer / Search / SCM / Chat / etc).

import React from 'react';
import { useStore } from '../shared/store';
import { ExplorerView } from './views/ExplorerView';
import { SearchView } from './views/SearchView';
import { ScmView } from './views/ScmView';
import { SettingsView } from './views/SettingsView';
import { ExtensionsView } from './views/ExtensionsView';
import { AgentsView } from './views/AgentsView';
import { DebugView } from './views/DebugView';
import { ChatAuxView } from './views/ChatAuxView';

export function Sidebar() {
  const view = useStore(s => s.sidebarView);
  let body: React.ReactNode;
  switch (view) {
    case 'explorer':   body = <ExplorerView />; break;
    case 'search':     body = <SearchView />; break;
    case 'scm':        body = <ScmView />; break;
    case 'extensions': body = <ExtensionsView />; break;
    case 'chat':       body = <ChatAuxView />; break;
    case 'agents':     body = <AgentsView />; break;
    case 'debug':      body = <DebugView />; break;
    case 'settings':
    default:           body = <SettingsView />; break;
  }
  return <div className="sidebar">{body}</div>;
}
