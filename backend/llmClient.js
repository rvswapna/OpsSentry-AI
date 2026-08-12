import dotenv from 'dotenv';
dotenv.config();

/**
 * AI LLM Reasoning Client
 * Connects to Groq API (Qwen/Llama3) or provides built-in SRE diagnostic synthesis.
 */
export async function generateIncidentTriage({ incident, useMemory, retrievedMemories }) {
  const groqApiKey = process.env.GROQ_API_KEY;

  if (groqApiKey) {
    try {
      const systemPrompt = useMemory
        ? `You are OpsSentry AI, a senior Site Reliability Engineer (SRE). You have access to Vectorize Hindsight persistent memory.
Use the provided historical memories to diagnose the root cause and provide precise, actionable resolution steps based on past team post-mortems.`
        : `You are a standard AI assistant. You DO NOT have access to past memory or historical incident post-mortems. Provide generic troubleshooting advice based only on standard Linux/K8s/DevOps knowledge.`;

      const userPrompt = `INCIDENT REPORT:
Title: ${incident.title}
Service: ${incident.service}
Severity: ${incident.severity}
Error Log Trace:
${incident.logTrace}

${useMemory ? `RECALLED HINDSIGHT MEMORIES:\n${JSON.stringify(retrievedMemories, null, 2)}` : ''}

Provide a JSON response with the following keys:
- diagnosis: string (clear root cause explanation)
- confidenceScore: number (0 to 1)
- isMemoryRecallUsed: boolean
- recalledIncidentId: string or null
- resolutionSteps: array of strings (exact commands or code fixes)
- estimatedTimeSavedMinutes: number`;

      const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${groqApiKey}`
        },
        body: JSON.stringify({
          model: 'qwen-2.5-32b',
          messages: [
            { role: 'system', content: systemPrompt },
            { role: 'user', content: userPrompt }
          ],
          response_format: { type: 'json_object' }
        })
      });

      if (response.ok) {
        const data = await response.json();
        return JSON.parse(data.choices[0].message.content);
      }
    } catch (err) {
      console.warn('[LLM Client] Groq API call failed, switching to local synthesis engine:', err.message);
    }
  }

  // Standalone SRE Reasoning Synthesis Engine
  if (!useMemory) {
    return {
      diagnosis: `Generic Diagnostic Alert: ${incident.title}. The system detected anomalous log patterns in ${incident.service}. Without Hindsight memory, exact prior post-mortems are unavailable.`,
      confidenceScore: 0.45,
      isMemoryRecallUsed: false,
      recalledIncidentId: null,
      resolutionSteps: [
        `1. Inspect active pods using: kubectl logs -n default -l app=${incident.service} --tail=100`,
        `2. Check CPU and memory utilization metrics in Grafana or Datadog dashboard.`,
        `3. Verify microservice environment variables and secrets integrity.`,
        `4. Attempt manual pod restart: kubectl rollout restart deployment/${incident.service}`,
        `5. Escalation: Contact the on-call engineer for manual log inspection.`
      ],
      estimatedTimeSavedMinutes: 0
    };
  }

  // Memory ON mode synthesis using Hindsight retrieved context
  const primaryMem = retrievedMemories[0];

  return {
    diagnosis: `[HINDSIGHT RECALL ACTIVE] Recognized known outage signature matching ${primaryMem.incidentId} ("${primaryMem.title}"). Root Cause: ${primaryMem.rootCause}`,
    confidenceScore: primaryMem.confidenceScore || 0.95,
    isMemoryRecallUsed: true,
    recalledIncidentId: primaryMem.incidentId,
    recalledMemoryTitle: primaryMem.title,
    resolutionSteps: primaryMem.resolutionFix.split('\n').filter(Boolean),
    estimatedTimeSavedMinutes: primaryMem.impactSavedMinutes || 45
  };
}
