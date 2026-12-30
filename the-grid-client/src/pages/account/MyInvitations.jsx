import { useEffect, useState } from 'react'
import { Navigate, useOutletContext } from 'react-router'
import { api } from '../../api'

const STATUSES = { PENDING: 'Waiting for your answer', ACCEPTED: 'Accepted', DECLINED: 'Declined', EXPIRED: 'Expired' }
const card = 'mb-4 rounded-md border border-line bg-surface p-4'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

export default function MyInvitations() {
  const { me, reloadMe } = useOutletContext()
  const signedIn = Boolean(me)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [now] = useState(() => new Date())
  const [sending, setSending] = useState(false)
  const [failed, setFailed] = useState({ id: null, message: '' })

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    api('GET', '/me/trainer-invitations')
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [signedIn])

  async function respond(id, accept) {
    setSending(true)
    setFailed({ id: null, message: '' })
    try {
      const invitation = await api('POST', `/trainer-invitations/${id}/respond`, { accept })
      setData((old) => old.map((i) => (i.id === id ? invitation : i)))
      if (accept) await reloadMe() // the user is a Trainer now
    } catch (e) {
      setFailed({ id, message: e.message })
    }
    setSending(false)
  }

  if (!me) return <Navigate to="/sign-in?next=/me/trainer-invitations" replace />
  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  return (
    <div className="max-w-[680px]">
      <title>Trainer invitations | The Grid</title>
      <h1>Trainer invitations</h1>
      {data.length === 0 && <p>Nobody has invited you to be a Trainer.</p>}
      {data.map((i) => {
        // The server marks old invitations as expired only once a day.
        const status = i.status === 'PENDING' && new Date(i.expires_at) <= now ? 'EXPIRED' : i.status
        return (
          <article key={i.id} className={card}>
            <h2 className="mb-1">{i.invited_by.name} invited you to be a Trainer</h2>
            <p className="mb-2 text-sm text-muted">
              Sent {formatTime(i.invited_at)}{status === 'PENDING' && `. Answer before ${formatTime(i.expires_at)}.`}
            </p>
            <p className="mb-0"><span className="status">{STATUSES[status]}</span></p>
            {failed.id === i.id && <p className="error mt-4 mb-0" role="alert">{failed.message}</p>}
            {status === 'PENDING' && (
              <div className="mt-4 flex gap-4">
                <button type="button" className="yes" disabled={sending} onClick={() => respond(i.id, true)}>Accept</button>
                <button type="button" className="no" disabled={sending} onClick={() => respond(i.id, false)}>Decline</button>
              </div>
            )}
          </article>
        )
      })}
    </div>
  )
}
