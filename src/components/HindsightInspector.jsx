import React, { useState } from 'react';
import { Database, Tag, Clock, Sparkles, Filter, Code, CheckCircle, Search } from 'lucide-react';

export default function HindsightInspector({ memories = [], onOpenPostMortem }) {
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedTag, setSelectedTag] = useState('ALL');

  const allTags = ['ALL', ...new Set(memories.flatMap(m => m.tags || []))];

  const filteredMemories = memories.filter(mem => {
    const matchesSearch = `${mem.title} ${mem.rootCause} ${mem.errorPattern}`.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesTag = selectedTag === 'ALL' || (mem.tags && mem.tags.includes(selectedTag));
    return matchesSearch && matchesTag;
  });

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '20px' }}>
      
      {/* Inspector Header */}
      <div className="glass-panel" style={{ padding: '20px' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '14px', marginBottom: '16px' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <Database size={22} color="var(--primary)" />
              <h2 style={{ fontSize: '1.15rem', fontWeight: 700 }}>Vectorize Hindsight Memory Bank</h2>
              <span className="badge badge-purple">{memories.length} Memories Stored</span>
            </div>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginTop: '4px' }}>
              Persistent knowledge graph indexing historical outage post-mortems, error traces, and team resolution steps.
            </p>
          </div>

          <button className="btn-primary" onClick={onOpenPostMortem}>
            <Sparkles size={16} /> Add New Post-Mortem Memory
          </button>
        </div>

        {/* Search & Tag Filter Bar */}
        <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap', alignItems: 'center' }}>
          
          <div style={{ position: 'relative', flex: 1, minWidth: '240px' }}>
            <Search size={16} color="var(--text-muted)" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }} />
            <input
              type="text"
              placeholder="Search memories by error pattern, root cause, or incident ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              style={{
                width: '100%',
                background: 'rgba(0, 0, 0, 0.4)',
                border: '1px solid var(--border-color)',
                borderRadius: '8px',
                padding: '8px 12px 8px 36px',
                color: 'var(--text-main)',
                fontSize: '0.85rem'
              }}
            />
          </div>

          <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
            {allTags.map(tag => (
              <button
                key={tag}
                onClick={() => setSelectedTag(tag)}
                style={{
                  background: selectedTag === tag ? 'var(--primary)' : 'rgba(255, 255, 255, 0.05)',
                  border: '1px solid var(--border-color)',
                  color: selectedTag === tag ? '#fff' : 'var(--text-muted)',
                  padding: '4px 10px',
                  borderRadius: '6px',
                  fontSize: '0.75rem',
                  fontWeight: 600,
                  cursor: 'pointer',
                  transition: 'all 0.15s ease'
                }}
              >
                {tag === 'ALL' ? 'All Tags' : `#${tag}`}
              </button>
            ))}
          </div>

        </div>
      </div>

      {/* Memory Cards Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: '16px' }}>
        {filteredMemories.map(mem => (
          <div key={mem.id} className="glass-panel" style={{ padding: '18px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            
            <div>
              {/* Top Row: Type & ID */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
                <span className={`badge ${
                  mem.type === 'episodic' ? 'badge-cyan' : mem.type === 'procedural' ? 'badge-purple' : 'badge-success'
                }`}>
                  {mem.type || 'episodic'} memory
                </span>
                <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                  ID: {mem.incidentId || mem.id}
                </span>
              </div>

              {/* Title */}
              <h3 style={{ fontSize: '0.95rem', fontWeight: 700, color: 'var(--text-main)', marginBottom: '8px' }}>
                {mem.title}
              </h3>

              {/* Root Cause */}
              <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '12px', lineHeight: 1.5 }}>
                <strong style={{ color: '#d1d5db' }}>Root Cause:</strong> {mem.rootCause}
              </div>

              {/* Verified Fix snippet */}
              <div className="code-box" style={{ fontSize: '0.78rem', marginBottom: '12px', maxHeight: '100px' }}>
                <div style={{ color: '#a5b4fc', fontSize: '0.72rem', fontWeight: 700, marginBottom: '4px' }}>VERIFIED RESOLUTION FIX:</div>
                <pre style={{ margin: 0, whiteSpace: 'pre-wrap' }}>{mem.resolutionFix}</pre>
              </div>
            </div>

            {/* Bottom Meta */}
            <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                {(mem.tags || []).map(t => (
                  <span key={t} style={{ fontSize: '0.7rem', color: '#9ca3af' }}>#{t}</span>
                ))}
              </div>
              <span style={{ fontSize: '0.72rem', color: '#34d399', fontWeight: 600 }}>
                {Math.round((mem.confidenceScore || 0.95) * 100)}% Vector Match
              </span>
            </div>

          </div>
        ))}
      </div>

    </div>
  );
}
