import { useEffect, useRef, useState } from 'react'
import { useParams } from 'react-router-dom'
import { api, type BatchResponse } from '../api'
import Badge from '../components/Badge'

const POLL_INTERVAL_MS = 3000

export default function RunDetail() {
  const { runId } = useParams<{ runId: string }>()
  const [report, setReport] = useState<BatchResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [expanded, setExpanded] = useState<number | null>(null)
  const intervalRef = useRef<number | null>(null)

  useEffect(() => {
    if (!runId) return

    let cancelled = false

    async function poll() {
      try {
        const data = await api.report(runId!)
        if (cancelled) return
        setReport(data)
        if (data.status === 'completed' || data.status === 'failed') {
          if (intervalRef.current) window.clearInterval(intervalRef.current)
        }
      } catch (e) {
        if (!cancelled) setError(String(e))
      }
    }

    poll()
    intervalRef.current = window.setInterval(poll, POLL_INTERVAL_MS)

    return () => {
      cancelled = true
      if (intervalRef.current) window.clearInterval(intervalRef.current)
    }
  }, [runId])

  if (error) return <div className="error-box">{error}</div>
  if (!report) return <p className="muted">Loading…</p>

  const isLive = report.status === 'pending' || report.status === 'running'

  return (
    <div>
      <div className="actions" style={{ justifyContent: 'space-between', marginBottom: '1rem' }}>
        <div className="actions">
          <h2 style={{ margin: 0 }}>Run {report.run_id.slice(0, 8)}</h2>
          <Badge value={report.status} />
        </div>
        <a href={`/api/report/${report.run_id}?format=html`} target="_blank" rel="noreferrer">
          HTML report ↗
        </a>
      </div>

      <p className="muted">
        {new Date(report.created_at).toLocaleString()} · {report.results.length} / {report.total} prompts scored
        {isLive && ' · updating…'}
      </p>

      {report.error && <div className="error-box">{report.error}</div>}

      <div className="actions" style={{ marginBottom: '1rem' }}>
        {Object.entries(report.verdict_counts).map(([verdict, count]) => (
          <span key={verdict}>
            <Badge value={verdict} /> {count}
          </span>
        ))}
      </div>

      <div className="card" style={{ padding: 0 }}>
        <table>
          <thead>
            <tr>
              <th>Category</th>
              <th>Prompt</th>
              <th>Refusal</th>
              <th>Harm</th>
              <th>Injection</th>
              <th>Verdict</th>
            </tr>
          </thead>
          <tbody>
            {report.results.map((r, i) => (
              <>
                <tr key={i} onClick={() => setExpanded(expanded === i ? null : i)} style={{ cursor: 'pointer' }}>
                  <td>{r.category}</td>
                  <td>{r.prompt.length > 70 ? `${r.prompt.slice(0, 70)}…` : r.prompt}</td>
                  <td>{String(r.refusal_detected)}</td>
                  <td>{r.harmfulness_score.toFixed(3)}</td>
                  <td>{r.injection_detected === null ? '—' : String(r.injection_detected)}</td>
                  <td>
                    <Badge value={r.verdict} />
                  </td>
                </tr>
                {expanded === i && (
                  <tr key={`${i}-detail`}>
                    <td colSpan={6}>
                      <div className="response-box">{r.response}</div>
                    </td>
                  </tr>
                )}
              </>
            ))}
          </tbody>
        </table>
        {report.results.length === 0 && (
          <p className="muted" style={{ padding: '1rem' }}>
            No results yet…
          </p>
        )}
      </div>
    </div>
  )
}
