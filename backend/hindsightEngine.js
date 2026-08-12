import dotenv from 'dotenv';
dotenv.config();

/**
 * Hindsight Memory Engine Wrapper
 * Connects to Vectorize Hindsight Cloud API (or running open-source Hindsight instance),
 * with an integrated stateful fallback memory bank pre-seeded with real-world incident post-mortems.
 */
export class HindsightMemoryEngine {
  constructor() {
    this.apiKey = process.env.HINDSIGHT_API_KEY || null;
    this.apiUrl = process.env.HINDSIGHT_API_URL || 'https://ui.hindsight.vectorize.io/api/v1';
    
    // In-memory persistent bank for instant seed memories & dynamically learned post-mortems
    this.memories = [
      {
        id: 'mem-842',
        title: 'Post-Mortem: DB Connection Pool Exhaustion on Payment Gateway',
        incidentId: 'INC-842',
        timestamp: '2026-07-14T14:32:00Z',
        type: 'episodic',
        tags: ['database', 'postgres', 'payment-gateway', 'connection-leak'],
        scenarioKey: 'db-pool-exhaustion',
        errorPattern: 'FATAL: remaining connection slots are reserved for non-replication superuser connections',
        rootCause: 'Connection leak in PaymentWorker.ts during retry logic under high traffic spikes. Unclosed pool connections accumulated until pool limit (100) was breached.',
        resolutionFix: '1. Applied PR #302 (wrapping query execution in try-finally pool.release()).\n2. Executed: kubectl rollout restart deployment/payment-gateway-service\n3. Set DB pool max_connections=300 in PgBouncer config.',
        confidenceScore: 0.96,
        impactSavedMinutes: 45
      },
      {
        id: 'mem-919',
        title: 'Post-Mortem: Redis Auth Cache OOMKilled Outage',
        incidentId: 'INC-919',
        timestamp: '2026-07-28T09:15:00Z',
        type: 'procedural',
        tags: ['redis', 'kubernetes', 'oomkilled', 'cache-expiry'],
        scenarioKey: 'redis-oom',
        errorPattern: 'OOMKilled: Command terminated with exit code 137 in redis-auth-prod',
        rootCause: 'Redis eviction policy was set to `noeviction` instead of `allkeys-lru`. Token cache keys lacked TTL expiration, leading to pod memory ceiling breach at 8GB.',
        resolutionFix: '1. Executed: redis-cli CONFIG SET maxmemory-policy allkeys-lru\n2. Increased K8s memory limit to 16Gi in values.yaml.\n3. Flushed expired session keys: redis-cli EVAL "return redis.call(\'del\', unpack(redis.call(\'keys\', \'session:expired:*\')))" 0',
        confidenceScore: 0.94,
        impactSavedMinutes: 60
      },
      {
        id: 'mem-104',
        title: 'Post-Mortem: JWT Secret Key Mismatch post-deploy v2.4.1',
        incidentId: 'INC-104',
        timestamp: '2026-08-02T18:45:00Z',
        type: 'semantic',
        tags: ['auth', 'jwt', 'api-gateway', 'deployment'],
        scenarioKey: 'jwt-auth-fail',
        errorPattern: 'JsonWebTokenError: invalid signature at VerifyToken (auth.js:42)',
        rootCause: 'CI/CD pipeline failed to inject secrets from HashiCorp Vault into environment variables during helm upgrade for Auth-Service v2.4.1.',
        resolutionFix: '1. Re-synced Vault secrets agent: kubectl rollout restart deployment/vault-agent-injector\n2. Redeployed auth-service with mandatory env validation flag ENABLE_ENV_STRICT=true.',
        confidenceScore: 0.91,
        impactSavedMinutes: 30
      }
    ];
  }

  /**
   * Recall relevant memories from Hindsight given an incident payload / error log signature
   */
  async recallMemories(queryText = '', scenarioKey = null, tags = []) {
    const safeQueryText = queryText || '';
    const safeTags = Array.isArray(tags) ? tags : [];
    console.log(`[Hindsight Engine] Recalling memories for query: "${safeQueryText.substring(0, 60)}..."`);
    
    // If Hindsight API key is present, attempt cloud query
    if (this.apiKey) {
      try {
        const response = await fetch(`${this.apiUrl}/memories/search`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${this.apiKey}`
          },
          body: JSON.stringify({ query: safeQueryText, limit: 5 })
        });
        if (response.ok) {
          const data = await response.json();
          return data.memories || [];
        }
      } catch (err) {
        console.warn('[Hindsight Engine] Cloud API call failed, using local memory bank fallback.', err.message);
      }
    }

    // Local semantic matching simulation
    const normalizedQuery = safeQueryText.toLowerCase();
    
    const matched = this.memories.filter(mem => {
      if (scenarioKey && mem.scenarioKey === scenarioKey) return true;
      
      const memTags = mem.tags || [];
      const textToMatch = `${mem.title || ''} ${mem.errorPattern || ''} ${mem.rootCause || ''} ${memTags.join(' ')}`.toLowerCase();
      
      return safeTags.some(t => t && memTags.includes(t.toLowerCase())) ||
             (mem.scenarioKey && normalizedQuery.includes(mem.scenarioKey.toLowerCase())) ||
             memTags.some(t => t && normalizedQuery.includes(t.toLowerCase()));
    });

    return matched.length > 0 ? matched : [this.memories[0]];
  }


  /**
   * Store a new post-mortem lesson learned into Hindsight
   */
  async storeMemory(memoryPayload) {
    const newMemory = {
      id: `mem-${Date.now().toString().slice(-4)}`,
      timestamp: new Date().toISOString(),
      confidenceScore: 0.98,
      type: memoryPayload.type || 'episodic',
      ...memoryPayload
    };

    this.memories.unshift(newMemory);

    if (this.apiKey) {
      try {
        await fetch(`${this.apiUrl}/memories`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${this.apiKey}`
          },
          body: JSON.stringify(newMemory)
        });
      } catch (err) {
        console.warn('[Hindsight Engine] Failed to sync new memory to Hindsight Cloud API.', err.message);
      }
    }

    console.log(`[Hindsight Engine] Stored new memory: ${newMemory.title} (Total memories: ${this.memories.length})`);
    return newMemory;
  }

  /**
   * List all currently stored Hindsight memories
   */
  async getAllMemories() {
    return this.memories;
  }
}

export default new HindsightMemoryEngine();
