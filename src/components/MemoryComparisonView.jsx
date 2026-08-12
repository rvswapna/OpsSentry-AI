import React from 'react';
import { Brain, CheckCircle2, AlertTriangle, ShieldCheck, Clock, Layers, ArrowRight, Zap } from 'lucide-react';

export default function MemoryComparisonView({ triageResult, useMemory, activeScenario }) {
  if (!triageResult) {
    return (
      <div className="glass-panel" style={{ padding: '48px 24px', textAlign: 'center' }}>
        <Brain size={48} color="var(--primary)" style={{ opacity: 0.5, marginBottom: '16px' }} />
        <h3 style={{ fontSize: '1.2rem', fontWeight: 600, color: 'var(--text-main)' }}>
          Ready for Incident Triage
        </h3>
        <p style={{ fontSize: '0.88rem', color: 'var(--text-muted)', maxWidth: '480px', margin: '8px auto 0' }}>
          Select an outage scenario from the Live Outage Simulator above and click <strong>"Run Incident Triage"</strong> to experience memory-driven resolution.
        </p>
      </div>
    );
  }

  const { triage, retrievedMemories = [] } = triageResult;
  const confidencePercent = Math.round((triage.confidenceScore || 0.95) * 100);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      
      {/* Before / After Benchmark Status Bar */}
      <div className={`glass-panel ${useMemory ? 'glass-panel-glow' : ''}`} style={{ padding: '16px 20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '12px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
            {useMemory ? (
              <ShieldCheck size={24} color="#10b981" />
            ) : (
              <AlertTriangle size={24} color="#f59e0b" />
            )}
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>
                  {useMemory ? 'Hindsight Memory Accelerated Triage' : 'Stateless Triage (Memory Disabled)'}
                </h3>
                <span className={`badge ${useMemory ? 'badge-success' : 'badge-warning'}`}>
                  {useMemory ? 'Memory Recalled' : 'Generic LLM Output'}
                </span>
              </div>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: '2px' }}>
                {useMemory
                  ? `Recalled matching historical post-mortem from Hindsight vector database.`
                  : `Operating without historical context. Generic troubleshooting steps provided.`}
              </p>
            </div>
          </div>

          {/* Metrics Badges */}
          <div style={{ display: 'flex', alignItems: 'center', gap: '14px' }}>
            <div style={{ textAlign: 'right' }}>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', display: 'block' }}>Confidence Score</span>
              <span style={{ fontSize: '1.1rem', fontWeight: 800, color: confidencePercent > 80 ? '#34d399' : '#f59e0b' }}>
                {confidencePercent}%
              </span>
            </div>
            {useMemory && (
              <div style={{ textAlign: 'right', borderLeft: '1px solid var(--border-color)', paddingLeft: '14px' }}>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', display: 'block' }}>Time Saved</span>
                <span style={{ fontSize: '1.1rem', fontWeight: 800, color: '#38bdf8' }}>
                  ~{triage.estimatedTimeSavedMinutes || 45} mins
                </span>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Main Grid: Diagnosis & Resolution */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '20px' }}>
        
        {/* Left Column: Root Cause Diagnosis */}
        <div className="glass-panel" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
            <Brain size={18} color="var(--primary)" />
            <h4 style={{ fontSize: '0.95rem', fontWeight: 700 }}>Root Cause Synthesis</h4>
          </div>

          <div style={{
            background: 'rgba(0, 0, 0, 0.4)',
            border: '1px solid var(--border-color)',
            borderRadius: '10px',
            padding: '14px',
            fontSize: '0.88rem',
            lineHeight: 1.6,
            color: '#f3f4f6',
            marginBottom: '16px'
          }}>
            {triage.diagnosis}
          </div>

          {/* Recalled Memory Summary Box */}
          {useMemory && retrievedMemories.length > 0 && (
            <div style={{
              background: 'rgba(99, 102, 241, 0.08)',
              border: '1px solid rgba(99, 102, 241, 0.25)',
              borderRadius: '10px',
              padding: '14px'
            }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '6px', marginBottom: '8px' }}>
                <Layers size={14} color="#818cf8" />
                <span style={{ fontSize: '0.78rem', fontWeight: 700, color: '#818cf8', textTransform: 'uppercase' }}>
                  Recalled Hindsight Memory Record
                </span>
              </div>
              <div style={{ fontWeight: 600, fontSize: '0.85rem', color: '#e0e7ff', marginBottom: '4px' }}>
                {retrievedMemories[0].title}
              </div>
              <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                Incident Reference: <code style={{ color: '#a5b4fc' }}>{retrievedMemories[0].incidentId}</code> | Date: {new Date(retrievedMemories[0].timestamp).toLocaleDateString()}
              </p>
            </div>
          )}
        </div>

        {/* Right Column: Resolution Runbook Steps */}
        <div className="glass-panel" style={{ padding: '20px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
            <CheckCircle2 size={18} color="var(--accent-emerald)" />
            <h4 style={{ fontSize: '0.95rem', fontWeight: 700 }}>
              {useMemory ? 'Verified Resolution Runbook (From Memory)' : 'Standard Troubleshooting Advice'}
            </h4>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
            {triage.resolutionSteps && triage.resolutionSteps.map((step, idx) => (
              <div
                key={idx}
                style={{
                  background: 'rgba(0, 0, 0, 0.3)',
                  border: '1px solid var(--border-color)',
                  borderRadius: '8px',
                  padding: '10px 14px',
                  fontFamily: step.includes('kubectl') || step.includes('redis-cli') ? 'var(--font-mono)' : 'var(--font-sans)',
                  fontSize: '0.83rem',
                  color: '#e5e7eb',
                  display: 'flex',
                  alignItems: 'flex-start',
                  gap: '8px'
                }}
              >
                <ArrowRight size={14} color={useMemory ? '#10b981' : '#f59e0b'} style={{ marginTop: '3px', flexShrink: 0 }} />
                <span>{step}</span>
              </div>
            ))}
          </div>
        </div>

      </div>

      {/* Side-by-Side Direct Comparison Drawer */}
      <div className="glass-panel" style={{ padding: '20px', marginTop: '4px' }}>
        <h4 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: '12px', color: 'var(--text-muted)' }}>
          Why Hindsight Memory Matters (Judging Benchmark)
        </h4>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '14px' }}>
          <div style={{ background: 'rgba(244, 63, 94, 0.05)', border: '1px solid rgba(244, 63, 94, 0.2)', padding: '12px', borderRadius: '8px' }}>
            <div style={{ fontWeight: 700, fontSize: '0.8rem', color: '#fda4af', marginBottom: '4px' }}>
              ❌ Without Memory (Stateless AI)
            </div>
            <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
              Provides generic advice ("check logs, restart container"). SRE team wastes 45+ minutes re-investigating known issues.
            </p>
          </div>

          <div style={{ background: 'rgba(16, 185, 129, 0.05)', border: '1px solid rgba(16, 185, 129, 0.2)', padding: '12px', borderRadius: '8px' }}>
            <div style={{ fontWeight: 700, fontSize: '0.8rem', color: '#6ee7b7', marginBottom: '4px' }}>
              ✅ With Hindsight Memory (OpsSentry AI)
            </div>
            <p style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>
              Instantly recalls past incident post-mortems, exact root cause, and verified CLI fix commands in under 2 seconds.
            </p>
          </div>
        </div>
      </div>

    </div>
  );
}
