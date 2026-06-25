import { useState } from 'react';
import ChatPanel from './chat/ChatPanel';
import { Workbench } from './code/Workbench';
import DesignCanvas from './canvas/DesignCanvas';
import JobsPanel from './jobs/JobsPanel';
import RoboticsPanel from './robotics/RoboticsPanel';
import CryptoPanel from './crypto/CryptoPanel';
import SettingsPanel from './components/SettingsPanel';
import type { Tab } from './types';

const TABS: { key: Tab; label: string }[] = [
  { key: 'chat',      label: 'Chat' },
  { key: 'code',      label: 'Code' },
  { key: 'design',    label: 'Design' },
  { key: 'jobs',      label: 'Jobs' },
  { key: 'robotics',  label: 'Robotics' },
  { key: 'crypto',    label: 'Crypto' },
  { key: 'settings',  label: '⚙️ Settings' },
];

export default function App() {
  const [tab, setTab] = useState<Tab>('chat');

  return (
    <div className="app">
      <div className="topbar">
        <span className="brand">⚡ OMNI-ASSISTANT</span>
        <div className="tabs">
          {TABS.map(t => (
            <button key={t.key}
                    className={`tab ${tab === t.key ? 'active' : ''}`}
                    onClick={() => setTab(t.key)}>
              {t.label}
            </button>
          ))}
        </div>
        <div className="spacer" />
        <span className="status-dot green" />
        <span style={{ fontSize: 11 }}>daemon:8000</span>
      </div>
      <div className="body">
        {tab === 'chat'      && <ChatPanel />}
        {tab === 'code'      && <Workbench />}
        {tab === 'design'    && <DesignCanvas />}
        {tab === 'jobs'      && <JobsPanel />}
        {tab === 'robotics'  && <RoboticsPanel />}
        {tab === 'crypto'    && <CryptoPanel />}
        {tab === 'settings'  && <SettingsPanel />}
      </div>
    </div>
  );
}
