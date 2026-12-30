import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Link, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const LEVELS = { BEGINNER: 'Beginner', INTERMEDIATE: 'Intermediate', ADVANCED: 'Advanced' }
const ENROLLMENT = {
  CONFIRMED: 'You are enrolled.',
  APPROVED: 'You are enrolled.',
  PENDING: 'Your enrollment is waiting for approval.',
  REJECTED: 'Your enrollment was rejected.',
  PAUSED: 'Your enrollment is paused because of a ban.',
}
const KINDS = { DOCUMENT: 'Document', CODE_SNIPPET: 'Code', PROBLEM_LINK: 'Problem', OTHER: 'Other' }
const facts = 'mb-8 grid gap-x-4 gap-y-2 rounded-md border border-line bg-surface p-4 sm:grid-cols-[180px_1fr]'
const term = 'text-muted'

function formatWeekly(day, time) {
  const clock = new Date(`2000-01-01T${time}`).toLocaleTimeString('en-GB', { hour: 'numeric', minute: '2-digit', hour12: true })
  return `${day[0]}${day.slice(1).toLowerCase()}s, ${clock}`
}

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
}

export default function Session() {
  const { me } = useOutletContext()
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads everything again
  const [sending, setSending] = useState(false)
  const [enrollError, setEnrollError] = useState('')

  const isStudent = Boolean(me?.roles.some((r) => r.role === 'STUDENT'))
  const isStaff = Boolean(
    me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR' || r.trainer_type === 'EXTERNAL') ||
      me?.active_scopes.some((s) => s.target_type === 'SESSION' && s.target_id === Number(id)),
  )

  useEffect(() => {
    let ignore = false
    async function load() {
      const [session, enrollments] = await Promise.all([
        api('GET', `/sessions/${id}`),
        isStudent ? api('GET', '/me/enrollments') : [],
      ])
      const enrollment = enrollments.find((e) => e.session_id === session.id)
      const isMember = enrollment?.status === 'CONFIRMED' || enrollment?.status === 'APPROVED'
      const materials = isMember || isStaff ? await api('GET', `/sessions/${id}/materials`) : null
      return { session, enrollment, materials }
    }
    load()
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [id, isStudent, isStaff, version])

  async function handleEnroll() {
    setSending(true)
    setEnrollError('')
    try {
      await api('POST', `/sessions/${id}/enroll`)
      setVersion((v) => v + 1)
    } catch (e) {
      setEnrollError(e.message)
    }
    setSending(false)
  }

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>

  const { session, enrollment, materials } = data
  const canManage =
    me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR') ||
    me?.active_scopes.some((s) => s.target_type === 'SESSION' && s.target_id === session.id)
  const canEmail =
    me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR') ||
    me?.active_scopes.some((s) => s.role === 'EXECUTIVE' && s.target_type === 'SESSION' && s.target_id === session.id)
  let blocked = ''
  if (session.status === 'CLOSED') blocked = 'This session is closed'
  else if (me?.is_banned) blocked = "You can't enroll while you are banned"

  return (
    <article>
      <title>{`${session.name} | The Grid`}</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="mb-2">{session.name}</h1>
          <p className="mb-0 flex flex-wrap gap-2">
            <span className="status">{LEVELS[session.type]}</span>
            {session.status === 'CLOSED' && <span className="status">Closed</span>}
          </p>
        </div>
        {!enrollment && (!me || isStudent) && (
          <div className="flex flex-wrap items-center gap-4">
            {me || blocked ? (
              <button type="button" className="primary" disabled={sending || Boolean(blocked)} onClick={handleEnroll}>
                {sending ? 'Enrolling...' : 'Enroll'}
              </button>
            ) : (
              <Link className="primary" to={`/sign-in?next=/sessions/${id}`}>Enroll</Link>
            )}
            <span className="text-muted empty:hidden">{blocked || (session.type !== 'BEGINNER' && 'Needs approval')}</span>
          </div>
        )}
      </header>
      {isStaff && (
        <nav className="mb-4 flex flex-wrap gap-4" aria-label="Manage this session">
          {canManage && <Link className="button" to={`/manage/sessions/${id}`}>Edit</Link>}
          <Link className="button" to={`/manage/sessions/${id}/members`}>Members</Link>
          {canManage && <Link className="button" to={`/manage/sessions/${id}/materials`}>Manage materials</Link>}
          {canEmail && <Link className="button" to={`/manage/announcements/new?item_type=SESSION&item_id=${id}`}>Email</Link>}
        </nav>
      )}

      <div className="max-w-[680px]">
        {enrollError && <p className="error" role="alert">{enrollError}</p>}
        <p role="status" className="font-bold empty:hidden">{enrollment && ENROLLMENT[enrollment.status]}</p>
        <img src={session.cover_photo || '/images/default-session.svg'} alt="" className="mb-4 max-h-80 w-full rounded-md object-cover" />
        <dl className={facts}>
          <dt className={term}>Time</dt>
          <dd>{formatWeekly(session.day_of_week, session.time)}</dd>
          <dt className={term}>Room</dt>
          <dd>{session.room}</dd>
          <dt className={term}>Trainers</dt>
          <dd className="flex flex-wrap gap-x-4">
            {session.trainers.length === 0 && 'None yet'}
            {session.trainers.map((t) => <Link key={t.id} to={`/users/${t.id}`}>{t.name}</Link>)}
          </dd>
        </dl>
        <Markdown>{withMentions(session.description)}</Markdown>
        <h2 className="mt-8">Syllabus</h2>
        <Markdown>{session.syllabus}</Markdown>

        {materials && (
          <section className="mt-8">
            <h2>Materials</h2>
            {materials.length === 0 && <p>No materials yet.</p>}
            {materials.map((m) => (
              <article key={m.id} className="mb-4 rounded-md border border-line bg-surface p-4">
                {m.cover_photo && <img src={m.cover_photo} alt="" className="mb-4 aspect-video w-full rounded-md object-cover" />}
                <h3 className="mb-2">{m.title} <span className="status font-normal">{KINDS[m.kind]}</span></h3>
                <Markdown>{withMentions(m.description)}</Markdown>
                {m.kind !== 'CODE_SNIPPET' && /^https?:\/\//.test(m.content) ? (
                  <a className="button" href={m.content} target="_blank" rel="noreferrer">Open</a>
                ) : (
                  <pre className="mb-0">{m.content}</pre>
                )}
              </article>
            ))}
          </section>
        )}
        <Link className="button" to="/sessions">All sessions</Link>
      </div>
    </article>
  )
}
