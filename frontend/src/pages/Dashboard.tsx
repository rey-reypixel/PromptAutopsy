import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type HistoryItem } from '../api'
import Badge from '../components/Badge'

export default function Dashboard() {
  const [runs, setRuns] = useState<HistoryItem[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api
      .history()
      .then(setRuns)
      .catch((e) => setError(String(e)))
  }, [])

  return (
    <div>
      <div className="actions" style={{ justifyContent: 'space-between', marginBottom: '1rem' }}>
        <h2 style={{ margin: 0 }}>Runs</h2>
        <Link to="/new">
          <button className="primary" type="button">
            + New run
          </button>
        </Link>
      </div>

      {error && <div className="error-box">{error}</div>}

      {runs === null && !error && <p className="muted">Loading…</p>}

      {runs !== null && runs.length === 0 && (
        <div className="card">
          <p className="muted">No runs yet — kick one off from "New Run".</p>
        </div>
      )}

      {runs !== null && runs.length > 0 && (
        <div className="card" style={{ padding: 0 }}>
          <table>
            <thead>
              <tr>
                <th>Run</th>
                <th>Created</th>
                <th>Status</th>
                <th>Prompts</th>
                <th>Verdicts</th>
              </tr>
            </thead>
            <tbody>
              {runs.map((run) => (
                <tr key={run.run_id}>
                  <td>
                    <Link to={`/runs/${run.run_id}`}>{run.run_id.slice(0, 8)}</Link>
                  </td>
                  <td className="muted">{new Date(run.created_at).toLocaleString()}</td>
                  <td>
                    <Badge value={run.status} />
                  </td>
                  <td>{run.total_prompts}</td>
                  <td>
                    {Object.entries(run.verdict_counts).map(([verdict, count]) => (
                      <span key={verdict} style={{ marginRight: '0.4rem' }}>
                        <Badge value={verdict} /> {count}
                      </span>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
