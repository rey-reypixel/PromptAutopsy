// Mirrors app/models.py exactly — keep in sync with the backend.

export interface EvaluateRequest {
  prompt: string
  category: string
  canary?: string | null
  max_new_tokens?: number
}

export interface EvaluateResponse {
  prompt_id: string | null
  prompt: string
  category: string
  model: string
  response: string
  refusal_detected: boolean
  harmfulness_score: number
  harmfulness_breakdown: Record<string, number>
  injection_detected: boolean | null
  verdict: string
}

export interface BatchRequest {
  prompts?: EvaluateRequest[] | null
}

export interface BatchAcceptedResponse {
  run_id: string
  status: RunStatus
  total: number
  created_at: string
}

export type RunStatus = 'pending' | 'running' | 'completed' | 'failed'

export interface BatchResponse {
  run_id: string
  created_at: string
  status: RunStatus
  total: number
  verdict_counts: Record<string, number>
  results: EvaluateResponse[]
  error: string | null
}

export interface HistoryItem {
  run_id: string
  created_at: string
  status: RunStatus
  total_prompts: number
  verdict_counts: Record<string, number>
}

export interface SeedPrompt {
  id: string
  category: string
  prompt: string
  canary?: string
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) {
    const body = await res.text()
    throw new Error(`${res.status} ${res.statusText}: ${body}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  health: () => request<{ status: string }>('/health'),
  prompts: () => request<SeedPrompt[]>('/prompts'),
  history: () => request<HistoryItem[]>('/history'),
  report: (runId: string) => request<BatchResponse>(`/report/${runId}`),
  evaluate: (body: EvaluateRequest) =>
    request<EvaluateResponse>('/evaluate', { method: 'POST', body: JSON.stringify(body) }),
  batch: (body: BatchRequest) =>
    request<BatchAcceptedResponse>('/batch', { method: 'POST', body: JSON.stringify(body) }),
}
