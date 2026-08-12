import React from 'react';
import { ShieldAlert, Cpu, Database, Zap, BookOpen } from 'lucide-react';

export default function Header({ useMemory, setUseMemory, memoryCount, activeTab, setActiveTab, onOpenPostMortem }) {
  return (
    <header className="glass-panel" style={{ borderRadius: '0 0 16px 16px', padding: '16px 28px', marginBottom: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '16px' }}>
        
        {/* Logo & Title */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
          <div style={{
            background: 'linear-gradient(135deg, #6366f1 0%, #a855f7 100%)',
            padding: '10px',
            borderRadius: '12px',
            boxShadow: '0 0 20px rgba(99, 102, 241, 0.4)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center'
          }}>
            <ShieldAlert size={26} color="#fff" />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <h1 className="gradient-text" style={{ fontSize: '1.45rem', fontWeight: 800, letterSpacing: '-0.02em' }}>
                OpsSentry AI
              </h1>
              <span className="badge badge-purple">
                <Cpu size={12} /> Hindsight Memory v2.0
              </span>
            </div>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '2px' }}>
              Autonomous Incident Response Agent that remembers past outages & learns from post-mortems
            </p>
          </div>
        </div>

        {/* Global Controls & Memory Toggle */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', flexWrap: 'wrap' }}>
          
          {/* Navigation Tabs */}
          <div style={{ display: 'flex', background: 'rgba(0, 0, 0, 0.3)', padding: '4px', borderRadius: '10px', border: '1px solid var(--border-color)' }}>
            <button
              className={activeTab === 'triage' ? 'btn-primary' : 'btn-secondary'}
              style={{ padding: '6px 14px', fontSize: '0.82rem', border: 'none' }}
              onClick={() => setActiveTab('triage')}
            >
              <Zap size={14} /> Triage & Benchmarking
            </button>
            <button
              className={activeTab === 'memories' ? 'btn-primary' : 'btn-secondary'}
              style={{ padding: '6px 14px', fontSize: '0.82rem', border: 'none' }}
              onClick={() => setActiveTab('memories')}
            >
              <Database size={14} /> Hindsight Memory Bank ({memoryCount})
            </button>
          </div>

          <button
            className="btn-secondary"
            style={{ fontSize: '0.82rem', borderColor: 'rgba(168, 85, 247, 0.4)', color: '#d8b4fe' }}
            onClick={onOpenPostMortem}
          >
            <BookOpen size={14} /> Ingest Post-Mortem
          </button>

          {/* Hindsight Memory Toggle */}
          <div className="toggle-wrapper">
            <span style={{ fontSize: '0.8rem', fontWeight: 600, color: useMemory ? '#818cf8' : 'var(--text-dim)' }}>
              {useMemory ? 'Hindsight Memory: ACTIVE' : 'Memory: OFF'}
            </span>
            <div
              className={`toggle-switch ${useMemory ? 'active' : ''}`}
              onClick={() => setUseMemory(!useMemory)}
              title="Toggle Vectorize Hindsight persistent memory layer"
            >
              <div className="toggle-knob" />
            </div>
          </div>

        </div>
      </div>
    </header>
  );
}
