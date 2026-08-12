import React, { useState } from 'react';
import { Play, Flame, AlertOctagon, Terminal, RefreshCw } from 'lucide-react';

export default function SimulatorPanel({ scenarios, selectedScenario, onSelectScenario, onRunTriage, loading }) {
  const [customLog, setCustomLog] = useState('');
  const [useCustom, setUseCustom] = useState(false);

  const handleRun = () => {
    if (useCustom && customLog.trim()) {
      onRunTriage({
        key: 'custom-outage',
        title: 'Custom Production Outage',
        service: 'custom-service',
        severity: 'CRITICAL',
        tags: ['custom', 'production'],
        logTrace: customLog
      });
    } else if (selectedScenario) {
      onRunTriage(selectedScenario);
    }
  };

  return (
    <div className="glass-panel" style={{ padding: '20px', marginBottom: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '16px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <Flame size={20} color="#f43f5e" />
          <h2 style={{ fontSize: '1.05rem', fontWeight: 700 }}>Live Outage Simulator</h2>
          <span className="badge badge-critical" style={{ fontSize: '0.68rem' }}>Demo Ready</span>
        </div>
        <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
          Trigger a simulated incident to test Hindsight memory recall
        </span>
      </div>

      {/* Scenario Chips */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: '12px', marginBottom: '16px' }}>
        {scenarios.map((sc) => {
          const isSelected = !useCustom && selectedScenario?.key === sc.key;
          return (
            <div
              key={sc.key}
              onClick={() => {
                setUseCustom(false);
                onSelectScenario(sc);
              }}
              style={{
                background: isSelected ? 'rgba(99, 102, 241, 0.12)' : 'rgba(255, 255, 255, 0.03)',
                border: isSelected ? '1px solid var(--primary)' : '1px solid var(--border-color)',
                borderRadius: '10px',
                padding: '12px 14px',
                cursor: 'pointer',
                transition: 'all 0.2s ease',
                boxShadow: isSelected ? '0 0 16px rgba(99, 102, 241, 0.2)' : 'none'
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '6px' }}>
                <span style={{ fontWeight: 600, fontSize: '0.88rem', color: isSelected ? '#a5b4fc' : 'var(--text-main)' }}>
                  {sc.title}
                </span>
                <span className={`badge ${sc.severity === 'CRITICAL' ? 'badge-critical' : 'badge-warning'}`}>
                  {sc.severity}
                </span>
              </div>
              <p style={{ fontSize: '0.76rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                Target: {sc.service}
              </p>
            </div>
          );
        })}

        {/* Custom Outage Scenario */}
        <div
          onClick={() => setUseCustom(true)}
          style={{
            background: useCustom ? 'rgba(168, 85, 247, 0.12)' : 'rgba(255, 255, 255, 0.03)',
            border: useCustom ? '1px solid var(--accent-purple)' : '1px solid var(--border-color)',
            borderRadius: '10px',
            padding: '12px 14px',
            cursor: 'pointer',
            transition: 'all 0.2s ease'
          }}
        >
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
            <span style={{ fontWeight: 600, fontSize: '0.88rem', color: useCustom ? '#d8b4fe' : 'var(--text-main)' }}>
              Custom Log Input
            </span>
            <span className="badge badge-purple">Custom</span>
          </div>
          <p style={{ fontSize: '0.76rem', color: 'var(--text-muted)' }}>
            Paste raw container or system logs
          </p>
        </div>
      </div>

      {/* Selected Scenario Details / Log Box */}
      {useCustom ? (
        <div style={{ marginBottom: '16px' }}>
          <textarea
            className="code-box"
            rows={4}
            placeholder="Paste your incident log trace here..."
            value={customLog}
            onChange={(e) => setCustomLog(e.target.value)}
            style={{ width: '100%', resize: 'vertical' }}
          />
        </div>
      ) : selectedScenario ? (
        <div style={{ marginBottom: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '6px' }}>
            <Terminal size={14} color="var(--accent-cyan)" />
            <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--accent-cyan)' }}>
              Active Error Log Stream ({selectedScenario.service}):
            </span>
          </div>
          <div className="code-box" style={{ maxHeight: '120px' }}>
            <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{selectedScenario.logTrace}</pre>
          </div>
        </div>
      ) : null}

      {/* Action Button */}
      <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
        <button
          className="btn-danger"
          onClick={handleRun}
          disabled={loading}
          style={{ minWidth: '180px', justifyContent: 'center' }}
        >
          {loading ? (
            <>
              <RefreshCw size={16} className="spin" style={{ animation: 'spin 1s linear infinite' }} />
              Querying Hindsight...
            </>
          ) : (
            <>
              <Play size={16} /> Run Incident Triage
            </>
          )}
        </button>
      </div>

      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  );
}
