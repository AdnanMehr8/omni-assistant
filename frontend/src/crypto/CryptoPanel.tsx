import { useState } from 'react';
import { api } from '../api';
import type { Exploit, ContractReport, TokenSafetyReport } from '../types';

type Tab = 'exploits' | 'defi' | 'audit' | 'token' | 'primitives';

const ROOTS = [
  '', 'price_manipulation', 'flashloan', 'reentrancy', 'precision_loss',
  'business_logic', 'donation_inflation', 'signature_replay',
];

export default function CryptoPanel() {
  const [tab, setTab] = useState<Tab>('exploits');

  return (
    <div className="pane">
      <div className="panel" style={{ flex: '0 0 auto' }}>
        <div className="row">
          {(['exploits','defi','audit','token','primitives'] as const).map(t => (
            <button key={t} className={tab === t ? 'primary' : ''} onClick={() => setTab(t)}>{t}</button>
          ))}
        </div>
      </div>
      {tab === 'exploits' && <ExploitsTab />}
      {tab === 'defi' && <DefiTab />}
      {tab === 'audit' && <AuditTab />}
      {tab === 'token' && <TokenTab />}
      {tab === 'primitives' && <PrimitivesTab />}
    </div>
  );
}

function ExploitsTab() {
  const [root, setRoot] = useState('');
  const [items, setItems] = useState<Exploit[]>([]);
  const [error, setError] = useState('');

  const search = async () => {
    try {
      const r = await api.exploits({ root_cause: root || undefined });
      setItems(r.items); setError('');
    } catch (e: any) { setError(e.message); }
  };

  return (
    <div className="panel flex" style={{ minHeight: 0 }}>
      <h3>DeFi Exploits</h3>
      <div className="row">
        <label>root_cause</label>
        <select value={root} onChange={e => setRoot(e.target.value)}>
          {ROOTS.map(r => <option key={r} value={r}>{r || '— any —'}</option>)}
        </select>
        <button onClick={search} className="primary">Search</button>
        {error && <span style={{ color: 'var(--red)' }}>{error}</span>}
      </div>
      <div style={{ flex: 1, overflow: 'auto', marginTop: 8 }}>
        <table>
          <thead>
            <tr><th>ID</th><th>Date</th><th>Chain</th><th>Protocol</th><th>Root</th><th>Summary</th></tr>
          </thead>
          <tbody>
            {items.map(e => (
              <tr key={e.id}>
                <td style={{ fontFamily: 'monospace' }}>{e.id}</td>
                <td>{e.date}</td>
                <td>{e.chain}</td>
                <td>{e.protocol}</td>
                <td><span className="badge amber">{e.root_cause}</span></td>
                <td>{e.summary}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <div style={{ color: 'var(--muted)' }}>Click Search to load exploits.</div>}
      </div>
    </div>
  );
}

function DefiTab() {
  const [ratio, setRatio] = useState(0.5);
  const [il, setIl] = useState<{ ratio: number; il_pct: number; position_value_ratio: number } | null>(null);
  const [error, setError] = useState('');

  const compute = async () => {
    try {
      // Sprint 1.8: deterministic real math, no LLM round-trip.
      const r = await api.defiIloss(ratio);
      setIl(r); setError('');
    } catch (e: any) { setError(e.message); }
  };

  return (
    <div className="panel flex">
      <h3>DeFi — Impermanent Loss (deterministic)</h3>
      <div className="row">
        <label>price ratio</label>
        <input type="range" min={0.05} max={3} step={0.05} value={ratio} onChange={e => setRatio(Number(e.target.value))} />
        <span style={{ fontFamily: 'monospace' }}>{ratio.toFixed(2)}</span>
        <button onClick={compute} className="primary">Compute</button>
        {error && <span style={{ color: 'var(--red)' }}>{error}</span>}
      </div>
      {il && (
        <div style={{ marginTop: 12 }}>
          <div className="row">
            <span>ratio</span><span style={{ fontFamily: 'monospace' }}>{il.ratio.toFixed(2)}x</span>
            <span>IL</span>
            <span className="badge amber">{il.il_pct.toFixed(4)}%</span>
            <span>value vs HODL</span>
            <span style={{ fontFamily: 'monospace' }}>{(il.position_value_ratio * 100).toFixed(4)}%</span>
          </div>
          <pre style={{ marginTop: 8, background: 'var(--bg)', padding: 8, borderRadius: 4 }}>{JSON.stringify(il, null, 2)}</pre>
        </div>
      )}
      <div style={{ marginTop: 16, color: 'var(--muted)', fontSize: 12 }}>
        Deterministic constant-product formula. No LLM involved.
      </div>
    </div>
  );
}

function AuditTab() {
  const [src, setSrc] = useState(
    'pragma solidity ^0.7.6;\ncontract V {\n  mapping(address => uint) public bal;\n  function withdraw() public {\n    uint amt = bal[msg.sender];\n    (bool ok,) = msg.sender.call{value: amt}("");\n    bal[msg.sender] = 0;\n  }\n  function setOwner(address _) public {}\n  function emergencyWithdraw() public {}\n  function auth() public { require(tx.origin == owner); }\n}'
  );
  const [report, setReport] = useState<ContractReport | null>(null);
  const [error, setError] = useState('');

  const analyze = async () => {
    try { setReport(await api.scan(src)); setError(''); }
    catch (e: any) { setError(e.message); }
  };

  return (
    <div className="panel flex">
      <h3>Contract Audit</h3>
      <textarea value={src} onChange={e => setSrc(e.target.value)} style={{ minHeight: 200, fontFamily: 'monospace' }} />
      <div className="row" style={{ marginTop: 8 }}>
        <button onClick={analyze} className="primary">Analyze</button>
        {error && <span style={{ color: 'var(--red)' }}>{error}</span>}
        {report && <span className={`badge ${report.risk_score >= 50 ? 'red' : report.risk_score >= 20 ? 'amber' : 'green'}`}>risk = {report.risk_score}/100</span>}
      </div>
      {report && (
        <table style={{ marginTop: 12 }}>
          <thead><tr><th>#</th><th>Rule</th><th>Severity</th><th>Line</th><th>Description</th></tr></thead>
          <tbody>
            {report.findings.map((f, i) => (
              <tr key={i}>
                <td>{i + 1}</td>
                <td>{f.rule}</td>
                <td><span className={`badge ${f.severity === 'HIGH' ? 'red' : 'amber'}`}>{f.severity}</span></td>
                <td>{f.line}</td>
                <td>{f.description}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}

function TokenTab() {
  const [mint, setMint] = useState('');
  const [json, setJson] = useState('{"mint_authority":"0x1","freeze_authority":null,"lp_burned":false,"supply_locked":false}');
  const [report, setReport] = useState<TokenSafetyReport | null>(null);
  const [error, setError] = useState('');

  const analyze = async () => {
    try {
      // Sprint 1.8: deterministic scoring (no LLM round-trip).
      let parsed: any;
      try { parsed = JSON.parse(json); }
      catch (e: any) { setError('Invalid JSON: ' + e.message); return; }
      // Normalize keys to the 4 checks the backend expects.
      const mint_info = {
        mint_authority_renounced: parsed.mint_authority_renounced
          ?? (parsed.mint_authority === null || parsed.mint_authority === undefined),
        freeze_authority_renounced: parsed.freeze_authority_renounced
          ?? (parsed.freeze_authority === null || parsed.freeze_authority === undefined),
        lp_burned: parsed.lp_burned ?? false,
        supply_locked: parsed.supply_locked ?? false,
      };
      const r = await api.tokenSafety({ mint_info });
      setReport(r); setError('');
    } catch (e: any) { setError(e.message); }
  };

  return (
    <div className="panel flex">
      <h3>Token Safety (Solana)</h3>
      <div className="grid-2">
        <div>
          <label>Mint address (display only)</label>
          <input value={mint} onChange={e => setMint(e.target.value)} style={{ width: '100%' }} />
        </div>
        <div>
          <label>Or mint_info JSON</label>
          <textarea value={json} onChange={e => setJson(e.target.value)} style={{ minHeight: 60 }} />
        </div>
      </div>
      <div className="row" style={{ marginTop: 8 }}>
        <button onClick={analyze} className="primary">Score</button>
        {error && <span style={{ color: 'var(--red)' }}>{error}</span>}
      </div>
      {report && (
        <div style={{ marginTop: 12 }}>
          <div className="row">
            <span>band</span>
            <span className={`badge ${report.band === 'safe' ? 'green' : report.band === 'caution' ? 'amber' : 'red'}`}>{report.band}</span>
            <span>· score {report.score}/100</span>
          </div>
          <table style={{ marginTop: 8 }}>
            <thead><tr><th>Check</th><th>Passed</th></tr></thead>
            <tbody>
              {Object.entries(report.checks).map(([k, v]) => (
                <tr key={k}>
                  <td>{k}</td>
                  <td>{v.passed ? '✓' : '✗'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function PrimitivesTab() {
  const [task, setTask] = useState('password storage');
  const [recs, setRecs] = useState<Array<{ name: string; category: string; notes: string }>>([]);
  const [error, setError] = useState('');

  const ask = async () => {
    try {
      const r = await api.primitivesRecommend(task);
      setRecs(r.recommendations || []); setError('');
    } catch (e: any) { setError(e.message); }
  };

  return (
    <div className="panel flex">
      <h3>Crypto Primitives (deterministic catalog)</h3>
      <div className="row">
        <input value={task} onChange={e => setTask(e.target.value)} style={{ flex: 1 }} />
        <button onClick={ask} className="primary">Recommend</button>
        {error && <span style={{ color: 'var(--red)' }}>{error}</span>}
      </div>
      {recs.length > 0 && (
        <table style={{ marginTop: 12 }}>
          <thead><tr><th>#</th><th>Name</th><th>Category</th><th>Notes</th></tr></thead>
          <tbody>
            {recs.map((p, i) => (
              <tr key={i}>
                <td>{i + 1}</td>
                <td style={{ fontFamily: 'monospace' }}>{p.name}</td>
                <td><span className="badge">{p.category}</span></td>
                <td>{p.notes}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
