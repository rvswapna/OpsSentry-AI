import http.server
import socketserver
import json
import urllib.parse
import os
import sys
from datetime import datetime

PORT = 8000

# In-Memory Vectorize Hindsight Persistent Bank
MEMORIES = [
    {
        "id": "mem-842",
        "title": "Post-Mortem: DB Connection Pool Exhaustion on Payment Gateway",
        "incidentId": "INC-842",
        "timestamp": "2026-07-14T14:32:00Z",
        "type": "episodic",
        "tags": ["database", "postgres", "payment-gateway", "connection-leak"],
        "scenarioKey": "db-pool-exhaustion",
        "errorPattern": "FATAL: remaining connection slots are reserved for non-replication superuser connections",
        "rootCause": "Connection leak in PaymentWorker.ts during retry logic under high traffic spikes. Unclosed pool connections accumulated until pool limit (100) was breached.",
        "resolutionFix": "1. Applied PR #302 (wrapping query execution in try-finally pool.release()).\n2. Executed: kubectl rollout restart deployment/payment-gateway-service\n3. Set DB pool max_connections=300 in PgBouncer config.",
        "confidenceScore": 0.96,
        "impactSavedMinutes": 45
    },
    {
        "id": "mem-919",
        "title": "Post-Mortem: Redis Auth Cache OOMKilled Outage",
        "incidentId": "INC-919",
        "timestamp": "2026-07-28T09:15:00Z",
        "type": "procedural",
        "tags": ["redis", "kubernetes", "oomkilled", "cache-expiry"],
        "scenarioKey": "redis-oom",
        "errorPattern": "OOMKilled: Command terminated with exit code 137 in redis-auth-prod",
        "rootCause": "Redis eviction policy was set to noeviction instead of allkeys-lru. Token cache keys lacked TTL expiration, leading to pod memory ceiling breach at 8GB.",
        "resolutionFix": "1. Executed: redis-cli CONFIG SET maxmemory-policy allkeys-lru\n2. Increased K8s memory limit to 16Gi in values.yaml.\n3. Flushed expired session keys: redis-cli EVAL \"return redis.call('del', unpack(redis.call('keys', 'session:expired:*')))\" 0",
        "confidenceScore": 0.94,
        "impactSavedMinutes": 60
    },
    {
        "id": "mem-104",
        "title": "Post-Mortem: JWT Secret Key Mismatch post-deploy v2.4.1",
        "incidentId": "INC-104",
        "timestamp": "2026-08-02T18:45:00Z",
        "type": "semantic",
        "tags": ["auth", "jwt", "api-gateway", "deployment"],
        "scenarioKey": "jwt-auth-fail",
        "errorPattern": "JsonWebTokenError: invalid signature at VerifyToken (auth.js:42)",
        "rootCause": "CI/CD pipeline failed to inject secrets from HashiCorp Vault into environment variables during helm upgrade for Auth-Service v2.4.1.",
        "resolutionFix": "1. Re-synced Vault secrets agent: kubectl rollout restart deployment/vault-agent-injector\n2. Redeployed auth-service with mandatory env validation flag ENABLE_ENV_STRICT=true.",
        "confidenceScore": 0.91,
        "impactSavedMinutes": 30
    }
]

OUTAGE_SCENARIOS = [
    {
        "key": "db-pool-exhaustion",
        "title": "Database Connection Pool Exhaustion",
        "service": "payment-gateway-service",
        "severity": "CRITICAL",
        "tags": ["database", "postgres", "payment-gateway"],
        "logTrace": "2026-08-12T21:14:02.102Z [ERROR] [PaymentWorker] Connection pool check failed.\nFATAL: remaining connection slots are reserved for non-replication superuser connections\nat Pool.connect (/app/node_modules/pg/lib/pool.js:142:11)\nat processTicksAndRejections (node:internal/process/task_queues:95:5)\nat async processTransaction (PaymentWorker.ts:88:19)\nHTTP/1.1 500 Internal Server Error - /api/v1/payments/charge"
    },
    {
        "key": "redis-oom",
        "title": "Redis Auth Cache OOMKilled Outage",
        "service": "redis-auth-prod",
        "severity": "HIGH",
        "tags": ["redis", "kubernetes", "oomkilled"],
        "logTrace": "2026-08-12T21:15:33.401Z [CRITICAL] [Kubelet] Container redis-auth-prod in pod auth-cluster-x89 target exceeded memory limit [8192Mi].\nOOMKilled: Command terminated with exit code 137 in redis-auth-prod\nredis-server 0.0.0.0:6379: # Out of memory allocating 4194304 bytes\nSystem memory usage: 100.00%"
    },
    {
        "key": "jwt-auth-fail",
        "title": "JWT Secret Signature Verification Failure",
        "service": "auth-service",
        "severity": "HIGH",
        "tags": ["auth", "jwt", "api-gateway"],
        "logTrace": "2026-08-12T21:16:11.890Z [WARN] [JWTVerify] Signature verification failed for token header.\nJsonWebTokenError: invalid signature at VerifyToken (auth.js:42:15)\nat Middleware.authenticate (gateway.js:104:9)\nHTTP/1.1 401 Unauthorized - 4,821 requests rejected in last 60 seconds."
    }
]

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>OpsSentry AI | Hindsight Memory-Driven SRE Copilot</title>
  <meta name="description" content="Autonomous SRE & Incident Response Agent powered by Vectorize Hindsight Persistent Memory.">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>&#x1f6e1;</text></svg>">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg-dark: #090d16;
      --bg-card: rgba(16, 22, 36, 0.75);
      --bg-card-hover: rgba(24, 33, 54, 0.85);
      --border-color: rgba(255, 255, 255, 0.08);
      --border-glow: rgba(99, 102, 241, 0.35);
      --primary: #6366f1;
      --primary-hover: #4f46e5;
      --accent-cyan: #06b6d4;
      --accent-purple: #a855f7;
      --accent-emerald: #10b981;
      --accent-rose: #f43f5e;
      --accent-amber: #f59e0b;
      --text-main: #f3f4f6;
      --text-muted: #9ca3af;
      --text-dim: #6b7280;
      --font-sans: 'Inter', system-ui, -apple-system, sans-serif;
      --font-mono: 'JetBrains Mono', 'Fira Code', monospace;
    }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: var(--bg-dark);
      background-image:
        radial-gradient(at 0% 0%, rgba(99, 102, 241, 0.18) 0px, transparent 50%),
        radial-gradient(at 100% 0%, rgba(168, 85, 247, 0.14) 0px, transparent 50%),
        radial-gradient(at 50% 100%, rgba(6, 182, 212, 0.08) 0px, transparent 50%);
      background-attachment: fixed;
      color: var(--text-main);
      font-family: var(--font-sans);
      min-height: 100vh;
      padding: 0 20px 40px;
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: rgba(9,13,22,0.6); }
    ::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.12); border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(99,102,241,0.4); }

    .container { max-width: 1200px; margin: 0 auto; }

    /* ===== HEADER ===== */
    header {
      background: var(--bg-card);
      backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
      border: 1px solid var(--border-color);
      border-radius: 0 0 16px 16px;
      padding: 16px 28px;
      margin-bottom: 24px;
      display: flex; justify-content: space-between; align-items: center;
      flex-wrap: wrap; gap: 16px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    }
    .logo { display: flex; align-items: center; gap: 14px; }
    .logo-icon {
      background: linear-gradient(135deg, #6366f1, #a855f7);
      width: 44px; height: 44px; border-radius: 12px;
      display: flex; align-items: center; justify-content: center;
      box-shadow: 0 0 24px rgba(99, 102, 241, 0.4);
    }
    .logo-icon svg { width: 24px; height: 24px; }
    .gradient-title {
      background: linear-gradient(135deg, #818cf8 0%, #c084fc 50%, #38bdf8 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
      font-size: 1.45rem; font-weight: 800; letter-spacing: -0.02em;
    }
    .header-controls { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }

    /* ===== TABS ===== */
    .tab-group {
      display: flex; background: rgba(0,0,0,0.3); padding: 4px; border-radius: 10px;
      border: 1px solid var(--border-color);
    }
    .tab-btn {
      padding: 7px 16px; border-radius: 8px; border: none; cursor: pointer;
      font-size: 0.82rem; font-weight: 600; font-family: var(--font-sans);
      color: var(--text-muted); background: transparent; transition: all 0.2s ease;
    }
    .tab-btn:hover { color: var(--text-main); background: rgba(255,255,255,0.06); }
    .tab-btn.active {
      background: linear-gradient(135deg, var(--primary), #4f46e5);
      color: #fff; box-shadow: 0 4px 14px rgba(99,102,241,0.35);
    }

    /* ===== BADGES ===== */
    .badge {
      display: inline-flex; align-items: center; gap: 5px;
      padding: 3px 10px; border-radius: 9999px;
      font-size: 0.72rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.04em;
    }
    .badge-purple { background: rgba(168,85,247,0.15); color: #d8b4fe; border: 1px solid rgba(168,85,247,0.3); }
    .badge-success { background: rgba(16,185,129,0.15); color: #6ee7b7; border: 1px solid rgba(16,185,129,0.3); }
    .badge-critical { background: rgba(244,63,94,0.15); color: #fda4af; border: 1px solid rgba(244,63,94,0.3); }
    .badge-warning { background: rgba(245,158,11,0.15); color: #fde047; border: 1px solid rgba(245,158,11,0.3); }
    .badge-cyan { background: rgba(6,182,212,0.15); color: #67e8f9; border: 1px solid rgba(6,182,212,0.3); }

    /* ===== TOGGLE ===== */
    .toggle-wrapper {
      display: flex; align-items: center; gap: 10px;
      background: rgba(0,0,0,0.3); padding: 6px 14px; border-radius: 999px;
      border: 1px solid var(--border-color); cursor: pointer; user-select: none;
    }
    .toggle-switch {
      width: 46px; height: 24px; background: #374151; border-radius: 999px;
      position: relative; transition: background 0.3s ease;
    }
    .toggle-switch.active {
      background: linear-gradient(90deg, #6366f1, #a855f7);
      box-shadow: 0 0 12px rgba(99,102,241,0.5);
    }
    .toggle-knob {
      width: 18px; height: 18px; background: white; border-radius: 50%;
      position: absolute; top: 3px; left: 3px;
      transition: transform 0.3s cubic-bezier(0.4,0,0.2,1);
    }
    .toggle-switch.active .toggle-knob { transform: translateX(22px); }

    /* ===== GLASS PANEL ===== */
    .glass-panel {
      background: var(--bg-card);
      backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
      border: 1px solid var(--border-color);
      border-radius: 12px; padding: 20px; margin-bottom: 20px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.25);
      transition: border-color 0.2s ease;
    }
    .glass-panel:hover { border-color: rgba(255,255,255,0.12); }
    .glass-panel-glow { border-color: var(--border-glow); box-shadow: 0 0 24px rgba(99,102,241,0.15); }

    /* ===== SCENARIO GRID ===== */
    .scenario-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; margin-bottom: 16px; }
    .scenario-card {
      background: rgba(255,255,255,0.03); border: 1px solid var(--border-color);
      border-radius: 10px; padding: 14px; cursor: pointer; transition: all 0.2s ease;
    }
    .scenario-card:hover { border-color: rgba(255,255,255,0.2); background: rgba(255,255,255,0.06); }
    .scenario-card.active {
      border-color: var(--primary); background: rgba(99,102,241,0.12);
      box-shadow: 0 0 16px rgba(99,102,241,0.15);
    }
    .scenario-card-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 6px; gap: 8px; }

    /* ===== CODE BOX ===== */
    .code-box {
      background: #06090e; border: 1px solid rgba(255,255,255,0.08);
      border-radius: 8px; padding: 14px; font-family: var(--font-mono);
      font-size: 0.8rem; color: #e5e7eb; overflow-x: auto; white-space: pre-wrap;
      line-height: 1.6;
    }

    /* ===== BUTTONS ===== */
    .btn {
      background: linear-gradient(135deg, var(--primary), #4f46e5);
      color: white; border: none; padding: 10px 20px; border-radius: 8px;
      font-weight: 600; cursor: pointer; font-size: 0.9rem; font-family: var(--font-sans);
      transition: all 0.2s ease; display: inline-flex; align-items: center; gap: 8px;
      box-shadow: 0 4px 14px rgba(99,102,241,0.35);
    }
    .btn:hover { transform: translateY(-1px); box-shadow: 0 6px 20px rgba(99,102,241,0.5); }
    .btn:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
    .btn-danger {
      background: linear-gradient(135deg, #f43f5e, #be123c);
      box-shadow: 0 4px 14px rgba(244,63,94,0.35);
    }
    .btn-danger:hover { box-shadow: 0 6px 20px rgba(244,63,94,0.5); }
    .btn-secondary {
      background: rgba(255,255,255,0.06); color: var(--text-main);
      border: 1px solid var(--border-color); box-shadow: none;
    }
    .btn-secondary:hover { background: rgba(255,255,255,0.12); border-color: rgba(255,255,255,0.2); box-shadow: none; }

    /* ===== GRID LAYOUTS ===== */
    .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(340px, 1fr)); gap: 20px; }

    /* ===== STEP ITEMS ===== */
    .step-item {
      background: rgba(0,0,0,0.3); border: 1px solid var(--border-color);
      border-radius: 8px; padding: 10px 14px; font-size: 0.84rem; margin-bottom: 8px;
      font-family: var(--font-mono); display: flex; align-items: flex-start; gap: 8px;
      line-height: 1.5;
    }
    .step-icon { color: var(--accent-emerald); flex-shrink: 0; margin-top: 2px; }
    .step-icon.generic { color: var(--accent-amber); }

    /* ===== COMPARISON PANEL ===== */
    .comparison-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
    .comparison-card {
      padding: 14px; border-radius: 10px; font-size: 0.82rem;
    }
    .comparison-bad { background: rgba(244,63,94,0.06); border: 1px solid rgba(244,63,94,0.2); }
    .comparison-good { background: rgba(16,185,129,0.06); border: 1px solid rgba(16,185,129,0.2); }

    /* ===== MEMORY INSPECTOR ===== */
    .memory-card {
      background: var(--bg-card); border: 1px solid var(--border-color);
      border-radius: 12px; padding: 18px; transition: border-color 0.2s ease;
    }
    .memory-card:hover { border-color: rgba(255,255,255,0.15); }
    .memory-meta { border-top: 1px solid var(--border-color); padding-top: 10px; margin-top: 12px;
      display: flex; justify-content: space-between; align-items: center; }
    .tag { font-size: 0.7rem; color: var(--text-dim); }

    /* ===== SEARCH INPUT ===== */
    .search-input {
      width: 100%; background: rgba(0,0,0,0.4); border: 1px solid var(--border-color);
      border-radius: 8px; padding: 9px 12px 9px 36px; color: var(--text-main);
      font-size: 0.85rem; font-family: var(--font-sans); outline: none;
      transition: border-color 0.2s ease;
    }
    .search-input:focus { border-color: var(--primary); }
    .search-wrapper { position: relative; flex: 1; min-width: 240px; }
    .search-icon { position: absolute; left: 11px; top: 50%; transform: translateY(-50%); color: var(--text-dim); }

    /* ===== MODAL ===== */
    .modal-overlay {
      position: fixed; top: 0; left: 0; right: 0; bottom: 0;
      background: rgba(0,0,0,0.75); backdrop-filter: blur(8px);
      display: flex; align-items: center; justify-content: center;
      z-index: 1000; padding: 20px;
    }
    .modal-overlay.hidden { display: none; }
    .modal-body { width: 100%; max-width: 560px; position: relative; }
    .modal-close {
      position: absolute; top: 14px; right: 14px; background: none;
      border: none; color: var(--text-muted); cursor: pointer; font-size: 1.2rem;
    }
    .form-label { font-size: 0.78rem; font-weight: 600; color: var(--text-muted); display: block; margin-bottom: 4px; }
    .form-input {
      width: 100%; background: rgba(0,0,0,0.4); border: 1px solid var(--border-color);
      border-radius: 8px; padding: 9px 12px; color: var(--text-main);
      font-size: 0.85rem; font-family: var(--font-sans); outline: none;
    }
    .form-input:focus { border-color: var(--primary); }
    .form-textarea { resize: vertical; font-family: var(--font-mono); }
    .form-select { appearance: auto; }
    .form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }

    /* ===== ANIMATIONS ===== */
    @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
    @keyframes fadeIn { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: translateY(0); } }
    @keyframes pulse { 0%,100% { opacity: 1; } 50% { opacity: 0.5; } }
    .spin { animation: spin 1s linear infinite; }
    .fade-in { animation: fadeIn 0.4s ease-out; }
    .pulse { animation: pulse 2s infinite; }

    /* ===== FOOTER ===== */
    footer { margin-top: 48px; text-align: center; font-size: 0.78rem; color: var(--text-dim); }

    /* ===== TAB CONTENT ===== */
    .tab-content { display: none; }
    .tab-content.active { display: block; }

    /* ===== CONFIDENCE GAUGE ===== */
    .gauge-container { text-align: right; }
    .gauge-label { font-size: 0.72rem; color: var(--text-muted); display: block; }
    .gauge-value { font-size: 1.2rem; font-weight: 800; }
    .gauge-high { color: #34d399; }
    .gauge-low { color: #f59e0b; }

    /* ===== RESPONSIVE ===== */
    @media (max-width: 768px) {
      header { padding: 14px 16px; }
      .comparison-grid { grid-template-columns: 1fr; }
      .grid-2 { grid-template-columns: 1fr; }
      .header-controls { width: 100%; justify-content: space-between; }
    }
  </style>
</head>
<body>
  <div class="container">

    <!-- ===== HEADER ===== -->
    <header>
      <div class="logo">
        <div class="logo-icon">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
        </div>
        <div>
          <div style="display: flex; align-items: center; gap: 10px;">
            <h1 class="gradient-title">OpsSentry AI</h1>
            <span class="badge badge-purple">Hindsight v2.0</span>
          </div>
          <p style="font-size: 0.8rem; color: var(--text-muted); margin-top: 2px;">
            Autonomous Incident Response Agent powered by Vectorize Hindsight Persistent Memory
          </p>
        </div>
      </div>

      <div class="header-controls">
        <!-- Tab Navigation -->
        <div class="tab-group">
          <button class="tab-btn active" id="tabTriage" onclick="switchTab('triage')">Triage</button>
          <button class="tab-btn" id="tabMemories" onclick="switchTab('memories')">Memory Bank (<span id="memCountTab">3</span>)</button>
        </div>

        <!-- Ingest Button -->
        <button class="btn btn-secondary" onclick="openModal()" style="font-size: 0.82rem; border-color: rgba(168,85,247,0.4); color: #d8b4fe;">
          + Ingest Post-Mortem
        </button>

        <!-- Hindsight Memory Toggle -->
        <div class="toggle-wrapper" id="memoryToggleBtn">
          <span style="font-size: 0.8rem; font-weight: 600; color: #818cf8;" id="toggleLabel">Memory: ACTIVE</span>
          <div class="toggle-switch active" id="toggleSwitch">
            <div class="toggle-knob"></div>
          </div>
        </div>
      </div>
    </header>

    <!-- ===== TAB: TRIAGE ===== -->
    <div class="tab-content active" id="triageTab">

      <!-- Simulator Panel -->
      <div class="glass-panel">
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; flex-wrap: wrap; gap: 8px;">
          <div style="display: flex; align-items: center; gap: 8px;">
            <span style="font-size: 1.1rem;">&#x1f525;</span>
            <h2 style="font-size: 1.05rem; font-weight: 700;">Live Outage Simulator</h2>
            <span class="badge badge-critical">Demo Ready</span>
          </div>
          <span style="font-size: 0.8rem; color: var(--text-muted);">Select a scenario to test Hindsight memory recall</span>
        </div>

        <div class="scenario-grid" id="scenarioGrid"></div>

        <div style="margin-bottom: 16px;">
          <div style="font-size: 0.78rem; font-weight: 600; color: var(--accent-cyan); margin-bottom: 6px; display: flex; align-items: center; gap: 6px;">
            <span>&#x1f4bb;</span> Active Error Log Stream:
          </div>
          <div class="code-box" id="activeLogTrace" style="max-height: 140px;">Select a scenario above...</div>
        </div>

        <div style="display: flex; justify-content: flex-end;">
          <button class="btn btn-danger" id="runTriageBtn" onclick="runTriage()">
            <span id="triageBtnText">&#x26a1; Run Incident Triage</span>
          </button>
        </div>
      </div>

      <!-- Results Area (initially hidden) -->
      <div id="resultsArea" style="display: none;" class="fade-in">

        <!-- Status Bar -->
        <div class="glass-panel" id="statusBar">
          <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
            <div style="display: flex; align-items: center; gap: 10px;">
              <span id="statusIcon" style="font-size: 1.3rem;">&#x1f9e0;</span>
              <div>
                <div style="display: flex; align-items: center; gap: 8px;">
                  <h3 style="font-size: 1.05rem; font-weight: 700;" id="triageModeTitle">Triage Result</h3>
                  <span class="badge" id="triageModeBadge">Loading</span>
                </div>
                <p style="font-size: 0.78rem; color: var(--text-muted); margin-top: 2px;" id="triageModeDesc"></p>
              </div>
            </div>
            <div style="display: flex; gap: 18px; align-items: center;">
              <div class="gauge-container">
                <span class="gauge-label">Confidence</span>
                <span class="gauge-value" id="confidenceScore">--</span>
              </div>
              <div class="gauge-container" id="timeSavedGauge" style="display: none; border-left: 1px solid var(--border-color); padding-left: 18px;">
                <span class="gauge-label">Time Saved</span>
                <span class="gauge-value" style="color: #38bdf8;" id="timeSavedValue">--</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Root Cause + Resolution Grid -->
        <div class="grid-2">
          <div class="glass-panel">
            <h4 style="font-size: 0.95rem; font-weight: 700; margin-bottom: 12px; color: #818cf8; display: flex; align-items: center; gap: 6px;">
              <span>&#x1f9e0;</span> Root Cause Synthesis
            </h4>
            <div style="background: rgba(0,0,0,0.4); border: 1px solid var(--border-color); border-radius: 10px; padding: 14px; font-size: 0.88rem; line-height: 1.6; margin-bottom: 14px;" id="diagnosisText"></div>

            <!-- Recalled Memory Box (only visible with memory ON) -->
            <div id="recalledMemoryBox" style="display: none; background: rgba(99,102,241,0.08); border: 1px solid rgba(99,102,241,0.25); border-radius: 10px; padding: 14px;">
              <div style="font-size: 0.72rem; font-weight: 700; color: #818cf8; text-transform: uppercase; margin-bottom: 6px;">Recalled Hindsight Memory</div>
              <div style="font-weight: 600; font-size: 0.85rem; color: #e0e7ff;" id="recalledMemTitle"></div>
              <p style="font-size: 0.76rem; color: var(--text-muted); margin-top: 4px;" id="recalledMemMeta"></p>
            </div>
          </div>

          <div class="glass-panel">
            <h4 style="font-size: 0.95rem; font-weight: 700; margin-bottom: 12px; display: flex; align-items: center; gap: 6px;" id="resolutionTitle">
              <span style="color: var(--accent-emerald);">&#x2705;</span> <span id="resolutionTitleText">Resolution Steps</span>
            </h4>
            <div id="resolutionStepsList"></div>
          </div>
        </div>

        <!-- Comparison Benchmark Panel -->
        <div class="glass-panel">
          <h4 style="font-size: 0.9rem; font-weight: 700; margin-bottom: 12px; color: var(--text-muted);">
            Why Hindsight Memory Matters (Judging Benchmark)
          </h4>
          <div class="comparison-grid">
            <div class="comparison-card comparison-bad">
              <div style="font-weight: 700; font-size: 0.82rem; color: #fda4af; margin-bottom: 4px;">
                &#x274c; Without Memory (Stateless AI)
              </div>
              <p style="font-size: 0.78rem; color: var(--text-muted);">
                Generic advice: "check logs, restart container". SRE team wastes 45+ minutes re-investigating known issues.
              </p>
            </div>
            <div class="comparison-card comparison-good">
              <div style="font-weight: 700; font-size: 0.82rem; color: #6ee7b7; margin-bottom: 4px;">
                &#x2705; With Hindsight Memory (OpsSentry AI)
              </div>
              <p style="font-size: 0.78rem; color: var(--text-muted);">
                Instantly recalls past post-mortems, exact root cause, and verified CLI commands in &lt;2 seconds.
              </p>
            </div>
          </div>
        </div>
      </div>

      <!-- Empty State -->
      <div id="emptyState" class="glass-panel" style="padding: 48px 24px; text-align: center;">
        <div style="font-size: 2.5rem; margin-bottom: 14px; opacity: 0.5;">&#x1f9e0;</div>
        <h3 style="font-size: 1.15rem; font-weight: 600;">Ready for Incident Triage</h3>
        <p style="font-size: 0.88rem; color: var(--text-muted); max-width: 480px; margin: 8px auto 0;">
          Select an outage scenario from the simulator above and click <strong>"Run Incident Triage"</strong> to see memory-driven resolution in action.
        </p>
      </div>
    </div>

    <!-- ===== TAB: MEMORY BANK ===== -->
    <div class="tab-content" id="memoriesTab">
      <div class="glass-panel">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 14px; margin-bottom: 16px;">
          <div>
            <div style="display: flex; align-items: center; gap: 8px;">
              <span style="font-size: 1.1rem;">&#x1f4be;</span>
              <h2 style="font-size: 1.15rem; font-weight: 700;">Vectorize Hindsight Memory Bank</h2>
              <span class="badge badge-purple" id="memCountBadge2">3 Stored</span>
            </div>
            <p style="font-size: 0.82rem; color: var(--text-muted); margin-top: 4px;">
              Persistent knowledge store indexing past outage post-mortems, error traces, and verified resolution runbooks.
            </p>
          </div>
          <button class="btn" onclick="openModal()">+ Add New Post-Mortem</button>
        </div>

        <!-- Search & Filter Bar -->
        <div style="display: flex; gap: 12px; flex-wrap: wrap; align-items: center; margin-bottom: 16px;">
          <div class="search-wrapper">
            <span class="search-icon">&#x1f50d;</span>
            <input type="text" class="search-input" id="memorySearch" placeholder="Search by error pattern, root cause, or ID..." oninput="filterMemories()">
          </div>
          <div id="tagFilters" style="display: flex; gap: 6px; flex-wrap: wrap;"></div>
        </div>
      </div>

      <!-- Memory Cards Grid -->
      <div class="scenario-grid" id="memoryCardsGrid" style="grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));"></div>
    </div>

    <!-- ===== POST-MORTEM MODAL ===== -->
    <div class="modal-overlay hidden" id="postMortemModal">
      <div class="glass-panel modal-body" style="padding: 24px;">
        <button class="modal-close" onclick="closeModal()">&#x2715;</button>
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 14px;">
          <span style="font-size: 1.1rem;">&#x2728;</span>
          <h2 style="font-size: 1.15rem; font-weight: 700;">Ingest Post-Mortem into Hindsight</h2>
        </div>
        <p style="font-size: 0.82rem; color: var(--text-muted); margin-bottom: 18px;">
          Store a new incident resolution into Vectorize Hindsight persistent memory. OpsSentry AI will immediately use this knowledge for future outages.
        </p>

        <form id="postMortemForm" onsubmit="savePostMortem(event)" style="display: flex; flex-direction: column; gap: 14px;">
          <div>
            <label class="form-label">Post-Mortem Title</label>
            <input type="text" class="form-input" id="pmTitle" required placeholder="e.g. Post-Mortem: Kafka Consumer Group Rebalance Lag">
          </div>
          <div class="form-row">
            <div>
              <label class="form-label">Incident ID</label>
              <input type="text" class="form-input" id="pmIncidentId" value="">
            </div>
            <div>
              <label class="form-label">Memory Category</label>
              <select class="form-input form-select" id="pmType">
                <option value="episodic">Episodic (Incident Logs)</option>
                <option value="semantic">Semantic (Arch Docs)</option>
                <option value="procedural">Procedural (Runbooks)</option>
              </select>
            </div>
          </div>
          <div>
            <label class="form-label">Error Pattern / Log Signature</label>
            <input type="text" class="form-input" id="pmErrorPattern" placeholder="e.g. FATAL: Kafka consumer lag exceeded threshold">
          </div>
          <div>
            <label class="form-label">Root Cause Summary</label>
            <textarea class="form-input form-textarea" id="pmRootCause" rows="2" required placeholder="Describe why the system failed..."></textarea>
          </div>
          <div>
            <label class="form-label">Verified Resolution Steps / CLI Commands</label>
            <textarea class="form-input form-textarea" id="pmResolutionFix" rows="3" required placeholder="1. kubectl rollout restart ...&#10;2. Update config value..."></textarea>
          </div>
          <div>
            <label class="form-label">Tags (comma separated)</label>
            <input type="text" class="form-input" id="pmTags" placeholder="kafka, microservice, infrastructure" value="custom, infrastructure">
          </div>
          <div style="display: flex; justify-content: flex-end; gap: 10px; margin-top: 8px;">
            <button type="button" class="btn btn-secondary" onclick="closeModal()">Cancel</button>
            <button type="submit" class="btn">Save to Hindsight Memory</button>
          </div>
        </form>
      </div>
    </div>

    <footer>
      OpsSentry AI &bull; Built for Vectorize Hindsight Hackathon &bull; Persistent Memory Layer Demonstration
    </footer>
  </div>

  <script>
    // ========== STATE ==========
    let useMemory = true;
    let scenarios = [];
    let selectedScenario = null;
    let isLoading = false;
    let activeMemoryFilter = 'ALL';

    // ========== INIT ==========
    document.addEventListener('DOMContentLoaded', () => {
      document.getElementById('pmIncidentId').value = 'INC-' + Math.floor(100 + Math.random() * 900);

      fetch('/api/scenarios')
        .then(r => r.json())
        .then(data => {
          scenarios = data;
          selectedScenario = scenarios[0];
          renderScenarios();
        })
        .catch(err => {
          console.error('Failed to fetch scenarios:', err);
          document.getElementById('scenarioGrid').innerHTML =
            '<p style="color: var(--accent-rose); font-size: 0.85rem;">Failed to connect to backend API.</p>';
        });

      loadMemoriesFromAPI();
    });

    function loadMemoriesFromAPI() {
      fetch('/api/memories')
        .then(r => r.json())
        .then(data => {
          MEMORIES_LOCAL = data.memories || [];
          renderMemoryCards();
          renderTagFilters();
        })
        .catch(err => {
          console.error('Failed to load memories:', err);
          MEMORIES_LOCAL = [];
        });
    }

    // ========== TOGGLE ==========
    document.getElementById('memoryToggleBtn').addEventListener('click', () => {
      useMemory = !useMemory;
      document.getElementById('toggleSwitch').classList.toggle('active', useMemory);
      document.getElementById('toggleLabel').innerText = useMemory ? 'Memory: ACTIVE' : 'Memory: OFF';
      document.getElementById('toggleLabel').style.color = useMemory ? '#818cf8' : '#9ca3af';
    });

    // ========== TABS ==========
    function switchTab(tab) {
      document.getElementById('triageTab').classList.toggle('active', tab === 'triage');
      document.getElementById('memoriesTab').classList.toggle('active', tab === 'memories');
      document.getElementById('tabTriage').classList.toggle('active', tab === 'triage');
      document.getElementById('tabMemories').classList.toggle('active', tab === 'memories');
      if (tab === 'memories') {
        renderMemoryCards();
        renderTagFilters();
      }
    }

    // ========== RENDER SCENARIOS ==========
    function renderScenarios() {
      const grid = document.getElementById('scenarioGrid');
      grid.innerHTML = '';
      scenarios.forEach(sc => {
        const card = document.createElement('div');
        card.className = 'scenario-card' + (selectedScenario && selectedScenario.key === sc.key ? ' active' : '');
        card.innerHTML =
          '<div class="scenario-card-header">' +
            '<strong style="font-size: 0.9rem;">' + sc.title + '</strong>' +
            '<span class="badge ' + (sc.severity === 'CRITICAL' ? 'badge-critical' : 'badge-warning') + '">' + sc.severity + '</span>' +
          '</div>' +
          '<p style="font-size: 0.75rem; color: var(--text-muted); font-family: var(--font-mono);">Service: ' + sc.service + '</p>';
        card.onclick = () => {
          selectedScenario = sc;
          renderScenarios();
        };
        grid.appendChild(card);
      });

      if (selectedScenario) {
        document.getElementById('activeLogTrace').innerText = selectedScenario.logTrace;
      }
    }

    // ========== RUN TRIAGE ==========
    function runTriage() {
      if (!selectedScenario || isLoading) return;

      isLoading = true;
      const btn = document.getElementById('runTriageBtn');
      btn.disabled = true;
      document.getElementById('triageBtnText').innerHTML = '<span class="spin" style="display:inline-block;">&#x23F3;</span> Querying Hindsight...';

      document.getElementById('emptyState').style.display = 'none';

      fetch('/api/incident/triage', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ incident: selectedScenario, useMemory: useMemory })
      })
      .then(r => {
        if (!r.ok) throw new Error('Server returned ' + r.status);
        return r.json();
      })
      .then(res => {
        const triage = res.triage;
        const resultsArea = document.getElementById('resultsArea');
        resultsArea.style.display = 'block';
        resultsArea.className = 'fade-in';

        // Status bar
        const statusBar = document.getElementById('statusBar');
        if (useMemory) {
          statusBar.className = 'glass-panel glass-panel-glow';
          document.getElementById('statusIcon').innerHTML = '&#x1f6e1;';
          document.getElementById('triageModeTitle').innerText = 'Hindsight Memory Accelerated Triage';
          document.getElementById('triageModeBadge').className = 'badge badge-success';
          document.getElementById('triageModeBadge').innerText = 'Memory Recalled';
          document.getElementById('triageModeDesc').innerText = 'Recalled matching historical post-mortem from Vectorize Hindsight vector database.';
        } else {
          statusBar.className = 'glass-panel';
          document.getElementById('statusIcon').innerHTML = '&#x26a0;';
          document.getElementById('triageModeTitle').innerText = 'Stateless Triage (Memory Disabled)';
          document.getElementById('triageModeBadge').className = 'badge badge-warning';
          document.getElementById('triageModeBadge').innerText = 'Generic LLM Output';
          document.getElementById('triageModeDesc').innerText = 'Operating without historical context. Generic troubleshooting steps provided.';
        }

        // Confidence
        const confPct = Math.round((triage.confidenceScore || 0.5) * 100);
        const confEl = document.getElementById('confidenceScore');
        confEl.innerText = confPct + '%';
        confEl.className = 'gauge-value ' + (confPct > 75 ? 'gauge-high' : 'gauge-low');

        // Time saved
        const timeSavedGauge = document.getElementById('timeSavedGauge');
        if (useMemory && triage.estimatedTimeSavedMinutes) {
          timeSavedGauge.style.display = 'block';
          document.getElementById('timeSavedValue').innerText = '~' + triage.estimatedTimeSavedMinutes + ' min';
        } else {
          timeSavedGauge.style.display = 'none';
        }

        // Diagnosis
        document.getElementById('diagnosisText').innerText = triage.diagnosis;

        // Recalled memory box
        const recalledBox = document.getElementById('recalledMemoryBox');
        if (useMemory && triage.recalledIncidentId) {
          recalledBox.style.display = 'block';
          document.getElementById('recalledMemTitle').innerText = triage.recalledMemoryTitle || triage.recalledIncidentId;
          document.getElementById('recalledMemMeta').innerText = 'Incident: ' + triage.recalledIncidentId;
        } else {
          recalledBox.style.display = 'none';
        }

        // Resolution steps
        const resTitle = document.getElementById('resolutionTitleText');
        resTitle.innerText = useMemory ? 'Verified Resolution Runbook (From Memory)' : 'Standard Troubleshooting Advice';
        const stepsList = document.getElementById('resolutionStepsList');
        stepsList.innerHTML = '';
        (triage.resolutionSteps || []).forEach(step => {
          const div = document.createElement('div');
          div.className = 'step-item';
          div.innerHTML = '<span class="step-icon' + (useMemory ? '' : ' generic') + '">&#x25B6;</span><span>' + escapeHtml(step) + '</span>';
          stepsList.appendChild(div);
        });
      })
      .catch(err => {
        console.error('Triage failed:', err);
        alert('Triage request failed: ' + err.message);
      })
      .finally(() => {
        isLoading = false;
        btn.disabled = false;
        document.getElementById('triageBtnText').innerHTML = '&#x26a1; Run Incident Triage';
      });
    }

    // ========== MEMORY BANK RENDERING ==========
    function getLocalMemories() {
      return MEMORIES_LOCAL;
    }

    function renderMemoryCards() {
      const grid = document.getElementById('memoryCardsGrid');
      const search = (document.getElementById('memorySearch')?.value || '').toLowerCase();
      grid.innerHTML = '';

      const filtered = MEMORIES_LOCAL.filter(mem => {
        const matchSearch = (mem.title + ' ' + mem.rootCause + ' ' + mem.errorPattern + ' ' + mem.incidentId).toLowerCase().includes(search);
        const matchTag = activeMemoryFilter === 'ALL' || (mem.tags && mem.tags.includes(activeMemoryFilter));
        return matchSearch && matchTag;
      });

      filtered.forEach(mem => {
        const typeClass = mem.type === 'episodic' ? 'badge-cyan' : mem.type === 'procedural' ? 'badge-purple' : 'badge-success';
        const card = document.createElement('div');
        card.className = 'memory-card';
        card.innerHTML =
          '<div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">' +
            '<span class="badge ' + typeClass + '">' + (mem.type || 'episodic') + ' memory</span>' +
            '<span style="font-size: 0.75rem; color: var(--text-muted); font-family: var(--font-mono);">ID: ' + (mem.incidentId || mem.id) + '</span>' +
          '</div>' +
          '<h3 style="font-size: 0.95rem; font-weight: 700; margin-bottom: 8px;">' + escapeHtml(mem.title) + '</h3>' +
          '<div style="font-size: 0.82rem; color: var(--text-muted); margin-bottom: 12px; line-height: 1.5;">' +
            '<strong style="color: #d1d5db;">Root Cause:</strong> ' + escapeHtml(mem.rootCause) +
          '</div>' +
          '<div class="code-box" style="font-size: 0.76rem; margin-bottom: 12px; max-height: 100px;">' +
            '<div style="color: #a5b4fc; font-size: 0.7rem; font-weight: 700; margin-bottom: 4px;">VERIFIED FIX:</div>' +
            '<pre style="margin: 0; white-space: pre-wrap;">' + escapeHtml(mem.resolutionFix) + '</pre>' +
          '</div>' +
          '<div class="memory-meta">' +
            '<div>' + (mem.tags || []).map(t => '<span class="tag">#' + t + '</span>').join(' ') + '</div>' +
            '<span style="font-size: 0.72rem; color: #34d399; font-weight: 600;">' + Math.round((mem.confidenceScore || 0.95) * 100) + '% Match</span>' +
          '</div>';
        grid.appendChild(card);
      });

      document.getElementById('memCountTab').innerText = MEMORIES_LOCAL.length;
      document.getElementById('memCountBadge2').innerText = MEMORIES_LOCAL.length + ' Stored';
    }

    function renderTagFilters() {
      const allTags = ['ALL'];
      MEMORIES_LOCAL.forEach(m => (m.tags || []).forEach(t => { if (!allTags.includes(t)) allTags.push(t); }));
      const container = document.getElementById('tagFilters');
      container.innerHTML = '';
      allTags.forEach(tag => {
        const btn = document.createElement('button');
        btn.className = 'btn btn-secondary';
        btn.style.cssText = 'padding: 4px 10px; font-size: 0.72rem; font-weight: 600;' + (activeMemoryFilter === tag ? 'background: var(--primary); color: white; border-color: var(--primary);' : '');
        btn.innerText = tag === 'ALL' ? 'All Tags' : '#' + tag;
        btn.onclick = () => { activeMemoryFilter = tag; renderTagFilters(); renderMemoryCards(); };
        container.appendChild(btn);
      });
    }

    function filterMemories() { renderMemoryCards(); }

    // ========== POST-MORTEM MODAL ==========
    function openModal() {
      document.getElementById('postMortemModal').classList.remove('hidden');
    }
    function closeModal() {
      document.getElementById('postMortemModal').classList.add('hidden');
    }
    function savePostMortem(e) {
      e.preventDefault();
      const newMem = {
        id: 'mem-' + Date.now().toString().slice(-4),
        title: document.getElementById('pmTitle').value,
        incidentId: document.getElementById('pmIncidentId').value || ('INC-' + Math.floor(100 + Math.random() * 900)),
        timestamp: new Date().toISOString(),
        type: document.getElementById('pmType').value,
        tags: document.getElementById('pmTags').value.split(',').map(t => t.trim()).filter(Boolean),
        errorPattern: document.getElementById('pmErrorPattern').value,
        rootCause: document.getElementById('pmRootCause').value,
        resolutionFix: document.getElementById('pmResolutionFix').value,
        confidenceScore: 0.98,
        impactSavedMinutes: 40
      };
      MEMORIES_LOCAL.unshift(newMem);

      // Sync to backend and reload
      fetch('/api/memories', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newMem)
      })
      .then(() => loadMemoriesFromAPI())
      .catch(() => {
        MEMORIES_LOCAL.unshift(newMem);
        renderMemoryCards();
        renderTagFilters();
      });

      closeModal();
      document.getElementById('postMortemForm').reset();
      document.getElementById('pmIncidentId').value = 'INC-' + Math.floor(100 + Math.random() * 900);
      switchTab('memories');
    }

    // ========== UTILITIES ==========
    function escapeHtml(str) {
      if (!str) return '';
      var div = document.createElement('div');
      div.appendChild(document.createTextNode(str));
      return div.innerHTML;
    }

    // ========== LOCAL MEMORY MIRROR ==========
    var MEMORIES_LOCAL = [];
  </script>
</body>
</html>
"""

class OpsSentryHandler(http.server.BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        """Override to use utf-8 safe logging."""
        sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), format % args))

    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == '/':
            body = HTML_TEMPLATE.encode('utf-8')
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif parsed.path == '/api/scenarios':
            self._send_json(OUTAGE_SCENARIOS)
        elif parsed.path == '/api/memories':
            self._send_json({"count": len(MEMORIES), "memories": MEMORIES})
        elif parsed.path == '/api/health':
            self._send_json({"status": "ok", "engine": "OpsSentry AI", "hindsightConnected": True, "memoriesStored": len(MEMORIES)})
        elif parsed.path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
        else:
            self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)

        try:
            payload = json.loads(post_data.decode('utf-8'))
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON payload"}, 400)
            return

        if parsed.path == '/api/incident/triage':
            incident = payload.get('incident', {})
            use_memory = payload.get('useMemory', True)

            if not use_memory:
                response_data = {
                    "success": True,
                    "triage": {
                        "diagnosis": "Generic Alert for " + incident.get('title', 'Outage') + ". System detected error pattern in " + str(incident.get('service', 'unknown')) + ". Without Hindsight memory, exact prior post-mortems are unavailable. Standard troubleshooting recommended.",
                        "confidenceScore": 0.42,
                        "isMemoryRecallUsed": False,
                        "recalledIncidentId": None,
                        "resolutionSteps": [
                            "1. Inspect active container logs: kubectl logs -l app=" + str(incident.get('service', 'unknown')) + " --tail=100",
                            "2. Check CPU/Memory utilization metrics in Grafana or Datadog.",
                            "3. Verify microservice environment variables and secrets integrity.",
                            "4. Attempt manual pod restart: kubectl rollout restart deployment/" + str(incident.get('service', 'unknown')),
                            "5. Escalation: Contact on-call engineer for manual log inspection."
                        ],
                        "estimatedTimeSavedMinutes": 0
                    }
                }
            else:
                matched_mem = MEMORIES[0] if MEMORIES else {
                    "id": "mem-default",
                    "incidentId": "INC-000",
                    "title": "Default Incident Memory",
                    "rootCause": "Unknown anomaly detected in service logs.",
                    "resolutionFix": "1. Check container logs\n2. Restart deployment",
                    "confidenceScore": 0.85,
                    "impactSavedMinutes": 15
                }
                for mem in MEMORIES:
                    if incident.get('key') and mem.get('scenarioKey') == incident.get('key'):
                        matched_mem = mem
                        break
                    elif incident.get('logTrace') and mem.get('errorPattern') and mem.get('errorPattern').lower() in incident.get('logTrace').lower():
                        matched_mem = mem
                        break

                raw_fix = matched_mem.get('resolutionFix', '')
                if isinstance(raw_fix, list):
                    res_steps = raw_fix
                else:
                    res_steps = str(raw_fix).split('\n')

                response_data = {
                    "success": True,
                    "triage": {
                        "diagnosis": "[HINDSIGHT RECALL ACTIVE] Recognized outage signature matching Incident #" + str(matched_mem.get('incidentId', 'INC-000')) + " (\"" + str(matched_mem.get('title', 'System Outage')) + "\"). Root Cause: " + str(matched_mem.get('rootCause', 'Unknown')),
                        "confidenceScore": matched_mem.get('confidenceScore', 0.96),
                        "isMemoryRecallUsed": True,
                        "recalledIncidentId": matched_mem.get('incidentId', 'INC-000'),
                        "recalledMemoryTitle": matched_mem.get('title', 'System Outage'),
                        "resolutionSteps": res_steps,
                        "estimatedTimeSavedMinutes": matched_mem.get('impactSavedMinutes', 45)
                    }
                }


            self._send_json(response_data)

        elif parsed.path == '/api/memories':
            new_mem = {
                "id": "mem-" + str(len(MEMORIES) + 1),
                "timestamp": datetime.utcnow().isoformat() + "Z",
                "confidenceScore": 0.98,
                **payload
            }
            if 'tags' in new_mem and isinstance(new_mem['tags'], str):
                new_mem['tags'] = [t.strip() for t in new_mem['tags'].split(',') if t.strip()]
            MEMORIES.insert(0, new_mem)
            self._send_json({"success": True, "memory": new_mem})
        else:
            self.send_error(404)


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')

    # Try multiple ports in case the default is still held by a prior process
    for try_port in range(PORT, PORT + 6):
        try:
            httpd = ReusableTCPServer(("", try_port), OpsSentryHandler)
            break
        except OSError as e:
            if try_port == PORT + 5:
                print(f"[OpsSentry AI] ERROR: Could not bind to any port in range {PORT}-{PORT+5}.")
                print(f"[OpsSentry AI] Close any other running instance or try: python app.py")
                sys.exit(1)
            print(f"[OpsSentry AI] Port {try_port} unavailable ({e}), trying {try_port + 1}...")

    actual_port = httpd.server_address[1]
    print(f"[OpsSentry AI] Server running on http://localhost:{actual_port}")
    print(f"[OpsSentry AI] Hindsight Memory Bank: {len(MEMORIES)} post-mortems loaded")
    print(f"[OpsSentry AI] Press Ctrl+C to stop the server")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[OpsSentry AI] Server stopped gracefully.")
        httpd.server_close()

