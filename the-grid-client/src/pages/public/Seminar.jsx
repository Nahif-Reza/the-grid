import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Link, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const facts = 'mb-8 grid gap-x-4 gap-y-2 rounded-md border border-line bg-surface p-4 sm:grid-cols-[180px_1fr]'
const term = 'text-muted'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
}

export default function Seminar() {
  const { me } = useOutletContext()
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [now] = useState(() => new Date())

  useEffect(() => {
    let ignore = false
    api('GET', `/seminars/${id}`)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [id])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>

  // 'REGISTERED', 'PAUSED' or null. After a cancelled registration, the Student may register again.
  const registered = data.my_registration?.status === 'CANCELLED' ? null : data.my_registration?.status
  const isStudent = me?.roles.some((r) => r.role === 'STUDENT')
  const registerPath = `/seminars/${id}/register`
  const canManage =
    me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR') ||
    me?.active_scopes.some((s) => s.role === 'EXECUTIVE' && s.target_type === 'SEMINAR' && s.target_id === data.id)
  let blocked = ''
  if (new Date(data.start_time) <= now) blocked = 'Registration closed when the seminar started'
  else if (me?.is_banned) blocked = "You can't register while you are banned"

  return (
    <article>
      <title>{`${data.title} | The Grid`}</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">{data.title}</h1>
        {!registered && (!me || isStudent) && (
          <div className="flex flex-wrap items-center gap-4">
            {blocked ? (
              <>
                <button type="button" className="primary" disabled>Register</button>
                <span className="text-muted">{blocked}</span>
              </>
            ) : (
              <Link className="primary" to={me ? registerPath : `/sign-in?next=${registerPath}`}>Register</Link>
            )}
          </div>
        )}
      </header>
      {canManage && (
        <nav className="mb-4 flex flex-wrap gap-4" aria-label="Manage this seminar">
          <Link className="button" to={`/manage/seminars/${id}`}>Edit or publish</Link>
          <Link className="button" to={`/manage/seminars/${id}/form`}>Questions</Link>
          <Link className="button" to={`/manage/seminars/${id}/registrations`}>Registrations</Link>
          <Link className="button" to={`/manage/announcements/new?item_type=SEMINAR&item_id=${id}`}>Email</Link>
        </nav>
      )}
      <div className="max-w-[680px]">
        {registered === 'REGISTERED' && <p><strong>You are registered.</strong> <Link className="button" to="/me/registrations">My registrations</Link></p>}
        {registered === 'PAUSED' && <p><strong>Your registration is paused because of a ban.</strong></p>}
        <img src={data.cover_photo || '/images/default-seminar.svg'} alt="" className="mb-4 max-h-80 w-full rounded-md object-cover" />
        <dl className={facts}>
          <dt className={term}>Starts</dt>
          <dd>{formatTime(data.start_time)}</dd>
          <dt className={term}>Room</dt>
          <dd>{data.room}</dd>
          <dt className={term}>Speaker</dt>
          <dd className="wrap-anywhere whitespace-pre-line">{data.speaker}</dd>
          <dt className={term}>Registered</dt>
          <dd>{data.registration_count}</dd>
        </dl>
        <Markdown>{withMentions(data.description)}</Markdown>
        <Link className="button" to="/seminars">All seminars</Link>
      </div>
    </article>
  )
}
