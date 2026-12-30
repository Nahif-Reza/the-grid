import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Navigate, useOutletContext } from 'react-router'
import { api } from '../../api'

const STATUSES = { ACTIVE: 'Active', ENDED: 'Ended', LIFTED_EARLY: 'Lifted early' }
const card = 'mb-4 rounded-md border border-line bg-surface p-4'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

// A date without a time is read as UTC, so it must be shown as UTC to stay the same day.
function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { ...day, timeZone: 'UTC' })
}

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
}

export default function MyBans() {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    api('GET', '/me/bans')
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [signedIn])

  if (!me) return <Navigate to="/sign-in?next=/me/bans" replace />
  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  return (
    <div className="max-w-[680px]">
      <title>My bans | The Grid</title>
      <h1>My bans</h1>
      {data.length === 0 && <p>You have never been banned.</p>}
      {data.map((ban) => (
        <article key={ban.id} className={card}>
          <h2 className="mb-1">{formatDate(ban.start_date)} to {formatDate(ban.end_date)}</h2>
          <p><span className="status">{STATUSES[ban.status]}</span></p>
          {ban.status === 'ACTIVE' && (
            <p>Until it ends, you can't register for events, enroll in sessions or use the AI coach.</p>
          )}
          <h3>Reason</h3>
          <Markdown>{withMentions(ban.reason)}</Markdown>
          {ban.evidence &&
            (/^https?:\/\//.test(ban.evidence) ? (
              <a className="button" href={ban.evidence} target="_blank" rel="noreferrer">See the evidence</a>
            ) : (
              <p className="mb-0">Evidence: {ban.evidence}</p>
            ))}
        </article>
      ))}
    </div>
  )
}
