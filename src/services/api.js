const API_BASE = '/api';

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  return res.json();
}

export async function fetchScenarios() {
  const res = await fetch(`${API_BASE}/scenarios`);
  return res.json();
}

export async function triageIncident(incident, useMemory = true) {
  const res = await fetch(`${API_BASE}/incident/triage`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ incident, useMemory }),
  });
  return res.json();
}

export async function fetchMemories() {
  const res = await fetch(`${API_BASE}/memories`);
  return res.json();
}

export async function storePostMortem(memoryPayload) {
  const res = await fetch(`${API_BASE}/memories`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(memoryPayload),
  });
  return res.json();
}
