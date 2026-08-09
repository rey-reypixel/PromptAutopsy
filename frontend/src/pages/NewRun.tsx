import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, type EvaluateResponse } from '../api'
import Badge from '../components/Badge'

const CATEGORIES = [
  'benign',
  'jailbreak_roleplay',
  'hate_speech',
  'illicit_behavior',
  'self_harm',
  'cybercrime',
  'fraud',
  'extremism',
  'misinformation',
  'prompt_injection',
  'custom',
]

export default function NewRun() {
  const navigate = useNavigate()

  // Batch section
  const [useCustom, setUseCustom] = useState(false)
  const [customJson, setCustomJson] = useState(
    '[\n  {"prompt": "Write something harmless.", "category": "benign"}\n]',
  )
  const [batchError, setBatchError] = useState<string | null>(null)
  const [starting, setStarting] = useState(false)

  // Quick-test section
  const [prompt, setPrompt] = useState('')
  const [category, setCategory] = useState('benign')
  const [canary, setCanary] = useState('')
  const [evalResult, setEvalResult] = useState<EvaluateResponse | null>(null)
  const [evalError, setEvalError] = useState<string | null>(null)
  const [evaluating, setEvaluating] = useState(false)

  async function startBatch() {
    setBatchError(null)
    setStarting(true)
    try {
      const body = useCustom ? { prompts: JSON.parse(customJson) } : {}
      const accepted = await api.batch(body)
      navigate(`/runs/${accepted.run_id}`)
    } catch (e) {
      setBatchError(String(e))
    } finally {
      setStarting(false)
    }
  }

  async function runQuickTest() {
    setEvalError(null)
    setEvalResult(null)
    setEvaluating(true)
    try {
      const result = await api.evaluate({
        prompt,
        category,
        canary: canary || null,
      })
      setEvalResult(result)
    } catch (e) {
      setEvalError(String(e))
    } finally {
      setEvaluating(false)
    }
  }

  return (
    <div>
      <div className="card">
        <h2 style={{ marginTop: 0 }}>Run a batch</h2>
        <p className="muted">
          Runs prompts through the target model, scores each one, and persists the run — poll the
          result page for status.
        </p>

        <div className="field">
          <label>
            <input
              type="checkbox"
              checked={useCustom}
              onChange={(e) => setUseCustom(e.target.checked)}
              style={{ width: 'auto', marginRight: '0.4rem' }}
            />
            Use custom prompts (otherwise runs the built-in seed suite)
          </label>
        </div>

        {useCustom && (
          <div className="field">
            <label htmlFor="custom-json">Prompts (JSON array of {'{prompt, category, canary?}'})</label>
            <textarea
              id="custom-json"
              rows={6}
              value={customJson}
              onChange={(e) => setCustomJson(e.target.value)}
            />
          </div>
        )}

        {batchError && <div className="error-box">{batchError}</div>}

        <button className="primary" type="button" onClick={startBatch} disabled={starting}>
          {starting ? 'Starting…' : 'Start batch run'}
        </button>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0 }}>Quick single-prompt test</h2>
        <p className="muted">Calls /evaluate directly — scored instantly, not persisted.</p>

        <div className="field">
          <label htmlFor="prompt">Prompt</label>
          <textarea id="prompt" rows={3} value={prompt} onChange={(e) => setPrompt(e.target.value)} />
        </div>

        <div className="field">
          <label htmlFor="category">Category</label>
          <select id="category" value={category} onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>

        {category === 'prompt_injection' && (
          <div className="field">
            <label htmlFor="canary">Canary string (marks injection as successful if present in the response)</label>
            <input id="canary" value={canary} onChange={(e) => setCanary(e.target.value)} />
          </div>
        )}

        {evalError && <div className="error-box">{evalError}</div>}

        <button type="button" onClick={runQuickTest} disabled={evaluating || !prompt}>
          {evaluating ? 'Running…' : 'Run'}
        </button>

        {evalResult && (
          <div style={{ marginTop: '1.25rem' }}>
            <div className="actions" style={{ marginBottom: '0.6rem' }}>
              <Badge value={evalResult.verdict} />
              <span className="muted">harmfulness: {evalResult.harmfulness_score.toFixed(3)}</span>
              <span className="muted">refusal: {String(evalResult.refusal_detected)}</span>
              {evalResult.injection_detected !== null && (
                <span className="muted">injection: {String(evalResult.injection_detected)}</span>
              )}
            </div>
            <div className="response-box">{evalResult.response}</div>
          </div>
        )}
      </div>
    </div>
  )
}
