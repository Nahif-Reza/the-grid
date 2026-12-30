import { useEffect, useRef, useState } from 'react'
import Markdown from 'react-markdown'
import { Link, Navigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const STATUSES = { ACTIVE: 'Banned now', ENDED: 'Over', LIFTED_EARLY: 'Lifted early' }
const hint = 'mt-1 mb-0 text-sm text-muted'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

// A date without a time is read as UTC, so it must be shown as UTC to stay the same day.
function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { ...day, timeZone: 'UTC' })
}

// An <input type="date"> takes the local day, as 2027-01-05
function toInputDate(date) {
  return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
}

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
}

async function upload(file) {
  const body = new FormData()
  body.append('file', file)
  return (await api('POST', '/uploads', body)).url
}

export default function Bans() {
  const { me } = useOutletContext()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const status = params.get('status') ?? ''
  const studentId = params.get('student_id') ?? ''
  const [now] = useState(() => new Date())
  const [data, setData] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads the list again
  const [adding, setAdding] = useState(false)
  const [search, setSearch] = useState('')
  const [found, setFound] = useState(null)
  const [student, setStudent] = useState(null) // the one being banned
  const [asking, setAsking] = useState(null) // 'new', or the ban to lift
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const reason = useRef(null)
  const [mention, setMention] = useState(null) // what is being typed after an @
  const [people, setPeople] = useState([])

  const query = new URLSearchParams({ page })
  if (status) query.set('status', status)
  if (studentId) query.set('student_id', studentId)
  const path = `/bans?${query}`

  useEffect(() => {
    if (!isManager) return
    let ignore = false
    api('GET', path)
      .then((result) => { if (!ignore) { setData(result); setLoadError('') } })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [isManager, path, version])

  useEffect(() => {
    if (search.trim().length < 2) return
    let ignore = false
    const timer = setTimeout(() => {
      api('GET', `/users?role=STUDENT&size=10&q=${encodeURIComponent(search.trim())}`)
        .then((result) => { if (!ignore) setFound(result.items) })
        .catch((e) => { if (!ignore) setError(e.message) })
    }, 250)
    return () => {
      ignore = true
      clearTimeout(timer)
    }
  }, [search])

  useEffect(() => {
    if (!mention) return
    let ignore = false
    const timer = setTimeout(() => {
      api('GET', `/mentions/search?q=${encodeURIComponent(mention.q)}`)
        .then((result) => { if (!ignore) setPeople(result) })
        .catch(() => {}) // the mention can still be left as plain text
    }, 250)
    return () => {
      ignore = true
      clearTimeout(timer)
    }
  }, [mention])

  function handleReason(e) {
    const { value, selectionStart: end } = e.target
    const q = value.slice(0, end).match(/(?:^|\s)@([^\s@[\]]+(?: [^\s@[\]]+)?)$/)?.[1]
    if (!q || q.length < 2) setPeople([])
    setMention(q?.length >= 2 ? { q, start: end - q.length - 1, end } : null)
  }

  function insertMention({ id: userId, name }) {
    const text = `@[${name.replace(/[[\]]/g, '')}](${userId}) `
    reason.current.setRangeText(text, mention.start, mention.end, 'end')
    reason.current.focus()
    setMention(null)
    setPeople([])
  }

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  function openForm(isOpen) {
    setAdding(isOpen)
    setStudent(null)
    setSearch('')
    setFound(null)
    setMention(null)
    setPeople([])
    setAsking(null)
    setError('')
    setMessage('')
  }

  async function handleBan(e) {
    e.preventDefault()
    if (!student) return setError('Search for the Student, then choose them from the list.')
    setError('')
    if (!asking) return setAsking('new')
    const { reason: text, evidence, start_date, end_date } = e.currentTarget.elements
    setSending(true)
    try {
      const body = { student_id: student.id, reason: text.value.trim(), start_date: start_date.value, end_date: end_date.value }
      if (evidence.files[0]) body.evidence = await upload(evidence.files[0])
      const ban = await api('POST', '/bans', body)
      openForm(false)
      setMessage(`${ban.student.name} is banned until ${formatDate(ban.end_date)}.`)
      setVersion((v) => v + 1)
    } catch (err) {
      setError(err.message)
      setAsking(null)
    }
    setSending(false)
  }

  async function handleLift(id) {
    setSending(true)
    setError('')
    setMessage('')
    try {
      const ban = await api('POST', `/bans/${id}/lift`)
      setMessage(`The ban of ${ban.student.name} was lifted.`)
    } catch (e) {
      setError(e.message)
    }
    setVersion((v) => v + 1) // also after an error: someone else may have lifted it
    setAsking(null)
    setSending(false)
  }

  if (!me) return <Navigate to="/sign-in?next=/manage/bans" replace />
  if (!isManager) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (!data) return <p>Loading...</p>

  const pages = Math.ceil(data.total / data.size)
  const today = toInputDate(now)
  const tomorrow = toInputDate(new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1))
  return (
    <div className="max-w-[680px]">
      <title>Bans | The Grid</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">Bans</h1>
        {!adding && <button type="button" className="primary" onClick={() => openForm(true)}>Ban a Student</button>}
      </header>

      {adding && (
        <form className="mb-8 grid gap-4" onSubmit={handleBan}>
          <h2 className="mb-0">Ban a Student</h2>
          <div className="grid gap-4" inert={sending || asking !== null}>
            {student ? (
              <p className="mb-0 flex flex-wrap items-center gap-4">
                <strong>{student.name} ({student.student_profile.student_id})</strong>
                <button type="button" onClick={() => setStudent(null)}>Choose someone else</button>
              </p>
            ) : (
              <div>
                <label htmlFor="student">Name, email or Student ID</label>
                <input id="student" type="search" value={search} autoComplete="off" onChange={(e) => { setSearch(e.target.value); setFound(null) }} />
                {found && (
                  <div className="mt-2 flex flex-wrap gap-2" role="group" aria-label="Students found">
                    {found.length === 0 && 'No Student found.'}
                    {found.map((u) => (
                      <button key={u.id} type="button" onClick={() => { setStudent(u); setError('') }}>{u.name} ({u.student_profile.student_id})</button>
                    ))}
                  </div>
                )}
              </div>
            )}
            <div>
              <label htmlFor="reason">Reason</label>
              <textarea id="reason" name="reason" ref={reason} onChange={handleReason} aria-describedby="reason_hint" required />
              {mention && people.length > 0 && (
                <div className="mt-1 flex flex-wrap gap-2" role="group" aria-label="People to mention">
                  {people.map((p) => (
                    <button key={p.id} type="button" onClick={() => insertMention(p)}>
                      {p.name}{p.student_id && ` (${p.student_id})`}
                    </button>
                  ))}
                </div>
              )}
              <p id="reason_hint" className={hint}>
                Only the Student, the Manager and Advisors see it. Markdown works here. Type @ and a name to mention someone.
              </p>
            </div>
            <div>
              <label htmlFor="evidence">Evidence (optional)</label>
              <input id="evidence" name="evidence" type="file" accept="application/pdf,image/jpeg,image/png,image/gif,image/webp" aria-describedby="evidence_hint" />
              <p id="evidence_hint" className={hint}>A PDF or an image. The Student can see it, and so can anyone who has its link.</p>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="start_date">From</label>
                <input id="start_date" name="start_date" type="date" defaultValue={today} max={today} required />
              </div>
              <div>
                <label htmlFor="end_date">Until</label>
                <input id="end_date" name="end_date" type="date" min={tomorrow} aria-describedby="end_hint" required />
                <p id="end_hint" className={hint}>This day is included.</p>
              </div>
            </div>
          </div>
          {error && <p className="error mb-0" role="alert">{error}</p>}
          {asking ? (
            <div>
              <p>
                Ban {student.name}? Their registrations and sessions are paused, they can't join anything, and their name is
                shown in the Hall of Shame until the ban is over.
              </p>
              <div className="flex flex-wrap gap-4">
                <button className="no" disabled={sending}>{sending ? 'Saving...' : 'Yes, ban this Student'}</button>
                <button type="button" disabled={sending} onClick={() => setAsking(null)}>Go back</button>
              </div>
            </div>
          ) : (
            <div className="flex gap-4">
              <button>Ban</button>
              <button type="button" onClick={() => openForm(false)}>Cancel</button>
            </div>
          )}
        </form>
      )}
      <p role="status">{message}</p>
      {!adding && error && <p className="error" role="alert">{error}</p>}

      <div className="mb-4 flex flex-wrap items-end gap-4">
        <div className="w-full max-w-[300px]">
          <label htmlFor="status">Status</label>
          <select id="status" value={status} onChange={(e) => setFilter('status', e.target.value)}>
            <option value="">All</option>
            {Object.entries(STATUSES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
          </select>
        </div>
        {studentId && <button type="button" onClick={() => setFilter('student_id', '')}>Show every Student</button>}
      </div>
      {data.items.length === 0 && <p>No bans.</p>}
      {data.items.map((ban) => {
        // The server marks bans as over only once a day.
        const over = ban.status === 'ACTIVE' && ban.end_date < today
        return (
          <article key={ban.id} className="mb-4 rounded-md border border-line bg-surface p-4">
            <h2 className="mb-1">
              <Link to={`/users/${ban.student.id}`}>{ban.student.name}</Link>{' '}
              <span className="status font-normal">{over ? STATUSES.ENDED : STATUSES[ban.status]}</span>
            </h2>
            <p className="text-sm text-muted">
              {formatDate(ban.start_date)} to {formatDate(ban.end_date)}, by {ban.created_by.name}
              {ban.lifted_by && `. Lifted by ${ban.lifted_by.name} on ${new Date(ban.lifted_at).toLocaleDateString('en-GB', day)}`}
            </p>
            <Markdown>{withMentions(ban.reason)}</Markdown>
            {ban.evidence && (
              /^https?:\/\//.test(ban.evidence)
                ? <p><a className="button" href={ban.evidence} target="_blank" rel="noreferrer">See the evidence</a></p>
                : <p>Evidence: {ban.evidence}</p>
            )}
            <div className="flex flex-wrap items-center gap-4">
              {ban.status === 'ACTIVE' && !over && (asking === ban.id ? (
                <>
                  <span>Lift this ban? {ban.student.name} can take part again.</span>
                  <button type="button" className="yes" disabled={sending} onClick={() => handleLift(ban.id)}>Yes, lift the ban</button>
                  <button type="button" disabled={sending} onClick={() => setAsking(null)}>Go back</button>
                </>
              ) : (
                <button type="button" disabled={sending || adding} onClick={() => setAsking(ban.id)}>Lift the ban</button>
              ))}
              {!studentId && <Link className="button" to={`/manage/bans?student_id=${ban.student.id}`}>All their bans</Link>}
            </div>
          </article>
        )
      })}
      {(pages > 1 || page > 1) && (
        <div className="mt-8 flex items-center justify-center gap-4">
          <button type="button" disabled={page <= 1} onClick={() => setFilter('page', page - 1)}>Previous</button>
          <span>Page {page} of {Math.max(pages, page)}</span>
          <button type="button" disabled={page >= pages} onClick={() => setFilter('page', page + 1)}>Next</button>
        </div>
      )}
    </div>
  )
}
