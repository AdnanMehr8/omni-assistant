// Auxiliary bar host — currently hosts the Codex-style mini chat.

import React from 'react';
import { ChatAuxView } from './views/ChatAuxView';

export function AuxiliaryBar() {
  return (
    <div className="auxiliary-bar">
      <ChatAuxView />
    </div>
  );
}
