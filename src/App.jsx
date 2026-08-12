import React, { useState, useEffect } from 'react';
import Header from './components/Header';
import SimulatorPanel from './components/SimulatorPanel';
import MemoryComparisonView from './components/MemoryComparisonView';
import HindsightInspector from './components/HindsightInspector';
import PostMortemModal from './components/PostMortemModal';
import { fetchScenarios, triageIncident, fetchMemories, storePostMortem } from './services/api';

export default function App() {
  const [useMemory, setUseMemory] = useState(true);
  const [activeTab, setActiveTab] = useState('triage');
  const [scenarios, setScenarios] = useState([]);
  const [selectedScenario, setSelectedScenario] = useState(null);
  const [triageResult, setTriageResult] = useState(null);
  const [memories, setMemories] = useState([]);
  const [loading, setLoading] = useState(false);
  const [isModalOpen, setIsModalOpen] = useState(false);

  useEffect(() => {
    // Initial data fetch
    fetchScenarios().then((data) => {
      setScenarios(data);
      if (data && data.length > 0) {
        setSelectedScenario(data[0]);
      }
    }).catch(err => console.warn('Could not fetch scenarios:', err));

    loadMemories();
  }, []);

  const loadMemories = async () => {
    try {
      const data = await fetchMemories();
      setMemories(data.memories || []);
    } catch (err) {
      console.warn('Could not fetch memories:', err);
    }
  };

  const handleRunTriage = async (incidentPayload) => {
    setLoading(true);
    try {
      const result = await triageIncident(incidentPayload, useMemory);
      setTriageResult(result);
    } catch (err) {
      console.error('Triage execution failed:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSavePostMortem = async (newMemory) => {
    try {
      await storePostMortem(newMemory);
      await loadMemories();
    } catch (err) {
      console.error('Failed to store post-mortem:', err);
    }
  };

  return (
    <div style={{ maxWidth: '1280px', margin: '0 auto', padding: '0 20px 40px' }}>
      
      {/* Top Header */}
      <Header
        useMemory={useMemory}
        setUseMemory={setUseMemory}
        memoryCount={memories.length}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onOpenPostMortem={() => setIsModalOpen(true)}
      />

      {/* Main Content Area */}
      <main>
        {activeTab === 'triage' ? (
          <>
            <SimulatorPanel
              scenarios={scenarios}
              selectedScenario={selectedScenario}
              onSelectScenario={setSelectedScenario}
              onRunTriage={handleRunTriage}
              loading={loading}
            />

            <MemoryComparisonView
              triageResult={triageResult}
              useMemory={useMemory}
              activeScenario={selectedScenario}
            />
          </>
        ) : (
          <HindsightInspector
            memories={memories}
            onOpenPostMortem={() => setIsModalOpen(true)}
          />
        )}
      </main>

      {/* Post Mortem Modal */}
      <PostMortemModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        onSave={handleSavePostMortem}
      />

      {/* Footer */}
      <footer style={{ marginTop: '48px', textAlign: 'center', fontSize: '0.8rem', color: 'var(--text-dim)' }}>
        OpsSentry AI • Built for Vectorize Hindsight Hackathon • Persistent Memory Layer Demonstration
      </footer>

    </div>
  );
}
