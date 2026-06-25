import { useState, useCallback, useEffect } from 'react';
import ChatPanel from './chat/ChatPanel';
import { Workbench } from './code/Workbench';
import SettingsPanel from './components/SettingsPanel';
import { useStore } from './shared/store';

type Tab = 'chat' | 'code' | 'settings';

const TABS: { key: Tab; label: string; icon: string }[] = [
  { key: 'chat',     label: 'Chat',     icon: '💬' },
  { key: 'code',     label: 'Code',     icon: '⌨️' },
  { key: 'settings', label: 'Settings', icon: '⚙️' },
];

export default function App() {
  const [tab, setTab] = useState<Tab>('chat');
  const openFile = useStore(s => s.openFile);
  const [dragOver, setDragOver] = useState(false);

  // Drag-and-drop: accept files dropped from OS onto the app window.
  // Electron exposes native file paths via event.dataTransfer.files[].path
  // when contextIsolation is on but the drop event is still native.
  const handleDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const files = Array.from(e.dataTransfer.files);
    if (!files.length) return;
    // Switch to code tab and open each file
    setTab('code');
    for (const f of files) {
      const path = (f as any).path || f.name;
      try {
        await openFile(path);
      } catch {} // skip files that can't be opened
    }
  }, [openFile]);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  }, []);

  const handleDragLeave = useCallback(() => setDragOver(false), []);

  // Listen for tray quick-chat events from Electron + OpenClaw events
  useEffect(() => {
    if (typeof window.OMNI !== 'undefined') {
      window.OMNI.on('tray:quickChat', () => {
        setTab('chat');
        // Focus the composer — ChatPanel listens for this event
        window.dispatchEvent(new CustomEvent('omni:focus-composer'));
      });
      window.OMNI.on('deeplink', (url: string) => {
        if (url.includes('command-palette')) setTab('code');
        else if (url.includes('toggle-sidebar')) {
          useStore.getState().toggleSidebar();
        } else if (url.includes('toggle-terminal')) {
          useStore.getState().togglePanel();
        } else if (url.includes('chat')) {
          setTab('chat');
        }
      });
      // OpenClaw gateway events forwarded from the main process
      window.OMNI.on('openclaw:message', (msg: any) => {
        useStore.getState().openclawPushMessage(msg);
      });
      window.OMNI.on('openclaw:channels', (channels: any[]) => {
        useStore.getState().openclawSetChannels(channels);
      });
      window.OMNI.on('openclaw:agents', (agents: any[]) => {
        useStore.getState().openclawSetAgents(agents);
      });
      window.OMNI.on('openclaw:status', (status: { connected: boolean }) => {
        const cur = useStore.getState().openclaw;
        useStore.setState({ openclaw: { ...cur, connected: status.connected } });
      });
      // Auto-connect to OpenClaw gateway on mount
      useStore.getState().openclawConnect();
    }
  }, []);

  return (
    <div className="app"
         onDrop={handleDrop}
         onDragOver={handleDragOver}
         onDragLeave={handleDragLeave}>
      <div className="topbar">
        <span className="brand">⚡ OMNI</span>
        <div className="tabs">
          {TABS.map(t => (
            <button key={t.key}
                    className={`tab ${tab === t.key ? 'active' : ''}`}
                    onClick={() => setTab(t.key)}>
              {t.icon} {t.label}
            </button>
          ))}
        </div>
        <div className="spacer" />
        <span className="status-dot green" />
        <span style={{ fontSize: 11 }}>daemon:8000</span>
        <OpenClawIndicator />
      </div>
      {dragOver && (
        <div className="drop-overlay">
          <div className="drop-overlay-content">
            <span className="drop-overlay-icon">📂</span>
            <span>Drop files to open in editor</span>
          </div>
        </div>
      )}
      <div className="body">
        {tab === 'chat'     && <ChatPanel />}
        {tab === 'code'     && <Workbench />}
        {tab === 'settings' && <SettingsPanel />}
      </div>
    </div>
  );
}

/** Tiny inline indicator showing OpenClaw gateway connection status. */
function OpenClawIndicator() {
  const oc = useStore(s => s.openclaw);
  const [tooltip, setTooltip] = useState('');
  return (
    <span style={{ fontSize: 11, display: 'inline-flex', alignItems: 'center', gap: 4, marginLeft: 8, cursor: 'default' }}
          title={oc.connected ? `OpenClaw: ${oc.channels.length} channels, ${oc.agents.length} agents` : 'OpenClaw not connected'}
          onMouseEnter={() => setTooltip(oc.connected ? `${oc.channels.length} ch · ${oc.agents.length} ag` : 'offline')}
          onMouseLeave={() => setTooltip('')}>
      <span className={`status-dot ${oc.connected ? 'green' : 'red'}`} />
      <span style={{ color: oc.connected ? 'var(--green)' : 'var(--muted)' }}>OC</span>
      {tooltip && <span className="muted" style={{ fontSize: 10 }}>{tooltip}</span>}
    </span>
  );
}
