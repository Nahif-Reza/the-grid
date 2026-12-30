import { useEffect, useState } from 'react'
import { Navigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const NAMES = { 1: 'Spring', 2: 'Summer', 3: 'Fall' }
const day = { day: 'numeric', month: 'short', year: 'numeric' }

// A date without a time is read as UTC, so it must be shown as UTC to stay the same day.
function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { ...day, timeZone: 'UTC' })
}

// An <input type="date"> takes the local day, as 2027-01-05
function toInputDate(date) {
  return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
}

export default function Semesters() {
  const { me } = useOutletContext()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const [now] = useState(() => new Date())
  const [data, setData] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads the list again
  const [adding, setAdding] = useState(false)
  const [editing, setEditing] = useState(null) // the semester whose end date is being changed
  const [asking, setAsking] = useState(null) // 'new', or the semester to go back to
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (!isManager) return
    let ignore = false
    api('GET', `/semesters?page=${page}`)
      .then((result) => { if (!ignore) { setData(result); setLoadError('') } })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [isManager, page, version])

  function open({ add = false, edit = null, ask = null }) {
    setAdding(add)
    setEditing(edit)
    setAsking(ask)
    setError('')
    setMessage('')
  }

  async function send(method, path, body, done) {
    setSending(true)
    setError('')
    try {
      const semester = await api(method, path, body)
      open({})
      setMessage(done(semester))
      setVersion((v) => v + 1)
    } catch (e) {
      setError(e.message)
      setAsking(null)
    }
    setSending(false)
  }

  function handleCreate(e) {
    e.preventDefault()
    if (!asking) return setAsking('new')
    const { year, semester_number, end_date } = e.currentTarget.elements
    send(
      'POST',
      '/semesters',
      { year: Number(year.value), semester_number: Number(semester_number.value), end_date: end_date.value },
      (s) => `${s.name} is the current semester now.`,
    )
  }

  function handleEndDate(e) {
    e.preventDefault()
    const end_date = e.currentTarget.elements.new_end_date.value
    send('PATCH', `/semesters/${editing}`, { end_date }, (s) => `${s.name} ends on ${formatDate(s.end_date)} now.`)
  }

  if (!me) return <Navigate to="/sign-in?next=/manage/semesters" replace />
  if (!isManager) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (!data) return <p>Loading...</p>

  const pages = Math.ceil(data.total / data.size)
  const tomorrow = toInputDate(new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1))
  const closing = 'The open sessions of the current semester will close. You can go back to it later.'
  return (
    <>
      <title>Semesters | The Grid</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">Semesters</h1>
        {!adding && <button type="button" className="primary" onClick={() => open({ add: true })}>New semester</button>}
      </header>

      {adding && (
        <form className="mb-8 grid max-w-[680px] gap-4" onSubmit={handleCreate}>
          <h2 className="mb-0">New semester</h2>
          <div className="grid gap-4 sm:grid-cols-3" inert={sending || asking !== null}>
            <div>
              <label htmlFor="semester_number">Semester</label>
              <select id="semester_number" name="semester_number">
                {Object.entries(NAMES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="year">Year</label>
              <input id="year" name="year" type="number" min="2000" max="2200" defaultValue={now.getFullYear()} required />
            </div>
            <div>
              <label htmlFor="end_date">Ends on</label>
              <input id="end_date" name="end_date" type="date" min={tomorrow} required />
            </div>
          </div>
          {error && <p className="error mb-0" role="alert">{error}</p>}
          {asking ? (
            <div>
              <p>It becomes the current semester at once. {data.total > 0 && closing}</p>
              <div className="flex flex-wrap gap-4">
                <button className="yes" disabled={sending}>Yes, start it</button>
                <button type="button" disabled={sending} onClick={() => setAsking(null)}>Go back</button>
              </div>
            </div>
          ) : (
            <div className="flex gap-4">
              <button className="primary">Create semester</button>
              <button type="button" onClick={() => open({})}>Cancel</button>
            </div>
          )}
        </form>
      )}

      <p role="status">{message}</p>
      {!adding && error && <p className="error" role="alert">{error}</p>}
      {data.items.length === 0 && <p>No semesters yet. Sessions can be created once there is one.</p>}
      {data.items.length > 0 && (
        <div className="relative overflow-x-auto">
          <table>
            <thead>
              <tr><th>Semester</th><th>Ends on</th><th>Set by</th><th><span className="sr-only">Actions</span></th></tr>
            </thead>
            <tbody>
              {data.items.map((s) => (
                <tr key={s.id}>
                  <td>{s.name} {s.is_current && <span className="status">Current</span>}</td>
                  <td className="whitespace-nowrap">{formatDate(s.end_date)}</td>
                  <td>{s.set_by.name}</td>
                  <td>
                    {editing === s.id ? (
                      <form className="flex flex-wrap items-end justify-end gap-2" onSubmit={handleEndDate}>
                        <div>
                          <label htmlFor="new_end_date">New end date</label>
                          <input id="new_end_date" name="new_end_date" type="date" min={tomorrow} defaultValue={s.end_date} required />
                        </div>
                        <button disabled={sending}>{sending ? 'Saving...' : 'Save'}</button>
                        <button type="button" disabled={sending} onClick={() => open({})}>Cancel</button>
                      </form>
                    ) : asking === s.id ? (
                      <div className="flex flex-wrap items-center justify-end gap-2">
                        <span>Make {s.name} the current semester? {closing}</span>
                        <button
                          type="button"
                          className="yes"
                          disabled={sending}
                          onClick={() => send('POST', `/semesters/${s.id}/set-current`, undefined, (r) => `${r.name} is the current semester now.`)}
                        >
                          Yes, make it current
                        </button>
                        <button type="button" disabled={sending} onClick={() => setAsking(null)}>Go back</button>
                      </div>
                    ) : (
                      <div className="flex justify-end gap-2">
                        {!s.is_current && <button type="button" className="whitespace-nowrap" disabled={sending} onClick={() => open({ ask: s.id })}>Make current</button>}
                        <button type="button" className="whitespace-nowrap" disabled={sending} onClick={() => open({ edit: s.id })}>Change end date</button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="mt-4 text-sm text-muted">A semester's sessions close by themselves on its end date. Moving the end date of the current semester to a later day opens them again.</p>
      {(pages > 1 || page > 1) && (
        <div className="mt-8 flex items-center justify-center gap-4">
          <button type="button" disabled={page <= 1} onClick={() => setParams({ page: page - 1 })}>Previous</button>
          <span>Page {page} of {Math.max(pages, page)}</span>
          <button type="button" disabled={page >= pages} onClick={() => setParams({ page: page + 1 })}>Next</button>
        </div>
      )}
    </>
  )
}
