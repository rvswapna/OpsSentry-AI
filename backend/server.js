import express from 'express';
import cors from 'cors';
import dotenv from 'dotenv';
import hindsightEngine from './hindsightEngine.js';
import { generateIncidentTriage } from './llmClient.js';

dotenv.config();

const app = express();
const PORT = process.env.PORT || 3001;

app.use(cors());
app.use(express.json());

// Pre-packaged Outage Scenarios for Live Hackathon Demo
const OUTAGE_SCENARIOS = [
  {
    key: 'db-pool-exhaustion',
    title: 'Database Connection Pool Exhaustion',
    service: 'payment-gateway-service',
    severity: 'CRITICAL',
    tags: ['database', 'postgres', 'payment-gateway'],
    logTrace: `2026-08-12T21:14:02.102Z [ERROR] [PaymentWorker] Connection pool check failed.
FATAL: remaining connection slots are reserved for non-replication superuser connections
at Pool.connect (/app/node_modules/pg/lib/pool.js:142:11)
at processTicksAndRejections (node:internal/process/task_queues:95:5)
at async processTransaction (PaymentWorker.ts:88:19)
HTTP/1.1 500 Internal Server Error - /api/v1/payments/charge`
  },
  {
    key: 'redis-oom',
    title: 'Redis Auth Cache OOMKilled Outage',
    service: 'redis-auth-prod',
    severity: 'HIGH',
    tags: ['redis', 'kubernetes', 'oomkilled'],
    logTrace: `2026-08-12T21:15:33.401Z [CRITICAL] [Kubelet] Container redis-auth-prod in pod auth-cluster-x89 target exceeded memory limit [8192Mi].
OOMKilled: Command terminated with exit code 137 in redis-auth-prod
redis-server 0.0.0.0:6379: # Out of memory allocating 4194304 bytes
System memory usage: 100.00%`
  },
  {
    key: 'jwt-auth-fail',
    title: 'JWT Secret Signature Verification Failure',
    service: 'auth-service',
    severity: 'HIGH',
    tags: ['auth', 'jwt', 'api-gateway'],
    logTrace: `2026-08-12T21:16:11.890Z [WARN] [JWTVerify] Signature verification failed for token header.
JsonWebTokenError: invalid signature at VerifyToken (auth.js:42:15)
at Middleware.authenticate (gateway.js:104:9)
HTTP/1.1 401 Unauthorized - 4,821 requests rejected in last 60 seconds.`
  }
];

// Health Check
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', engine: 'OpsSentry AI', hindsightConnected: true });
});

// Get Outage Scenarios
app.get('/api/scenarios', (req, res) => {
  res.json(OUTAGE_SCENARIOS);
});

// Triage Incident Endpoint (Accepts memoryToggle boolean)
app.post('/api/incident/triage', async (req, res) => {
  try {
    const { incident, useMemory = true } = req.body;

    if (!incident || !incident.logTrace) {
      return res.status(400).json({ error: 'Incident payload with logTrace is required.' });
    }

    let retrievedMemories = [];
    if (useMemory) {
      retrievedMemories = await hindsightEngine.recallMemories(
        incident.logTrace,
        incident.key || null,
        incident.tags || []
      );
    }

    const triageResult = await generateIncidentTriage({
      incident,
      useMemory,
      retrievedMemories
    });

    res.json({
      success: true,
      timestamp: new Date().toISOString(),
      useMemory,
      retrievedMemories: useMemory ? retrievedMemories : [],
      triage: triageResult
    });
  } catch (error) {
    console.error('Triage error:', error);
    res.status(500).json({ error: 'Failed to process incident triage.', details: error.message });
  }
});

// Get All Memories Stored in Hindsight
app.get('/api/memories', async (req, res) => {
  try {
    const memories = await hindsightEngine.getAllMemories();
    res.json({ count: memories.length, memories });
  } catch (error) {
    res.status(500).json({ error: 'Failed to fetch memories.' });
  }
});

// Store New Post-Mortem Memory into Hindsight
app.post('/api/memories', async (req, res) => {
  try {
    const newMem = await hindsightEngine.storeMemory(req.body);
    res.json({ success: true, memory: newMem });
  } catch (error) {
    res.status(500).json({ error: 'Failed to store memory.' });
  }
});

app.listen(PORT, () => {
  console.log(`🚀 OpsSentry AI Backend running on http://localhost:${PORT}`);
});
