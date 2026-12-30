import { useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext } from 'react-router'
import { api } from '../../api'

const STATUSES = {
  CONFIRMED: 'Enrolled',
  APPROVED: 'Enrolled',
  PENDING: 'Waiting for approval',
  REJECTED: 'Rejected',
  PAUSED: 'Paused by a ban',
}
const card = 'mb-4 rounded-md border border-line bg-surface p-4'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

export default function MyEnrollments() {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    api('GET', '/me/enrollments')
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [signedIn])

  if (!me) return <Navigate to="/sign-in?next=/me/enrollments" replace />
  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  return (
    <div className="max-w-[680px]">
      <title>My sessions | The Grid</title>
      <h1>My sessions</h1>
      {data.length === 0 && <p>You haven't enrolled in a session yet. <Link className="button" to="/sessions">See the sessions</Link></p>}
      {data.map((e) => (
        <article key={e.id} className={card}>
          <h2 className="mb-1"><Link to={`/sessions/${e.session_id}`}>{e.session_name}</Link></h2>
          <p className="mb-2 text-sm text-muted">Enrolled on {formatTime(e.enrolled_at)}</p>
          <p className="mb-0"><span className="status">{STATUSES[e.status]}</span></p>
        </article>
      ))}
    </div>
  )
}
