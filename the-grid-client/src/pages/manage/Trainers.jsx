import { useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const STATUSES = { PENDING: 'Waiting for an answer', ACCEPTED: 'Accepted', DECLINED: 'Declined', EXPIRED: 'Expired' }
const GENDERS = { MALE: 'Male', FEMALE: 'Female' }
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatDay(value) {
  return new Date(value).toLocaleDateString('en-GB', day)
}

export default function Trainers() {
  const { me } = useOutletContext()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const status = params.get('status') ?? ''
  const [now] = useState(() => new Date())
  const [data, setData] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads the list again
  const [adding, setAdding] = useState(false)
  const [type, setType] = useState('INTERNAL')
  const [search, setSearch] = useState('')
  const [found, setFound] = useState(null)
  const [student, setStudent] = useState(null) // the one being invited
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const path = `/trainer-invitations?page=${page}${status && `&status=${encodeURIComponent(status)}`}`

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
    setError('')
    setMessage('')
  }

  async function handleSubmit(e) {
    e.preventDefault()
    const form = e.currentTarget
    if (type === 'INTERNAL' && !student) return setError('Search for the Student, then choose them from the list.')
    let body = { trainer_type: 'INTERNAL', user_id: student?.id }
    if (type === 'EXTERNAL') {
      const values = [...new FormData(form)].filter(([name]) => name !== 'type').map(([name, value]) => [name, value.trim() || null])
      body = { trainer_type: 'EXTERNAL', ...Object.fromEntries(values) }
    }
    setSending(true)
    setError('')
    try {
      const { invitee, expires_at } = await api('POST', '/trainer-invitations', body)
      openForm(false)
      setMessage(
        `${invitee.name} was invited. The website doesn't tell them, so ask them to sign in${type === 'EXTERNAL' ? ` with Google as ${body.email}` : ''} ` +
        `and accept it under "Trainer invitations" before ${formatDay(expires_at)}.`,
      )
      setVersion((v) => v + 1)
    } catch (err) {
      setError(err.message)
    }
    setSending(false)
  }

  if (!me) return <Navigate to="/sign-in?next=/manage/trainers" replace />
  if (!isManager) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (!data) return <p>Loading...</p>

  const pages = Math.ceil(data.total / data.size)
  return (
    <>
      <title>Trainers | The Grid</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">Trainers</h1>
        {!adding && <button type="button" className="primary" onClick={() => openForm(true)}>Invite a Trainer</button>}
      </header>
      <p className="flex flex-wrap gap-4">
        <Link className="button" to="/manage/people?role=TRAINER">See the Trainers</Link>
        <Link className="button" to="/manage/scopes">Give a Trainer a session</Link>
      </p>

      {adding && (
        <form className="mb-8 grid max-w-[680px] gap-4" onSubmit={handleSubmit}>
          <h2 className="mb-0">Invite a Trainer</h2>
          <div className="grid gap-4" inert={sending}>
            <div>
              <label htmlFor="type">Who</label>
              <select id="type" name="type" value={type} onChange={(e) => { setType(e.target.value); setError('') }}>
                <option value="INTERNAL">A Student of the club</option>
                <option value="EXTERNAL">Someone from outside</option>
              </select>
            </div>
            {type === 'INTERNAL' && student && (
              <p className="mb-0 flex flex-wrap items-center gap-4">
                <strong>{student.name} ({student.student_profile.student_id})</strong>
                <button type="button" onClick={() => setStudent(null)}>Choose someone else</button>
              </p>
            )}
            {type === 'INTERNAL' && !student && (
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
            {type === 'EXTERNAL' && (
              <>
                <div>
                  <label htmlFor="email">Email of their Google account</label>
                  <input id="email" name="email" type="email" required />
                </div>
                <div>
                  <label htmlFor="name">Name</label>
                  <input id="name" name="name" maxLength={100} required />
                </div>
                <div>
                  <label htmlFor="gender">Gender</label>
                  <select id="gender" name="gender" defaultValue="" required>
                    <option value="" disabled>Choose</option>
                    {Object.entries(GENDERS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
                  </select>
                </div>
                <div>
                  <label htmlFor="organization">Organization (optional)</label>
                  <input id="organization" name="organization" maxLength={200} />
                </div>
                <div>
                  <label htmlFor="university_name">University (optional)</label>
                  <input id="university_name" name="university_name" maxLength={200} />
                </div>
                <div>
                  <label htmlFor="codeforces_profile">Codeforces profile (optional)</label>
                  <input id="codeforces_profile" name="codeforces_profile" type="url" placeholder="https://codeforces.com/profile/" maxLength={200} />
                </div>
              </>
            )}
          </div>
          {error && <p className="error mb-0" role="alert">{error}</p>}
          <div className="flex gap-4">
            <button className="primary" disabled={sending}>{sending ? 'Inviting...' : 'Invite'}</button>
            <button type="button" disabled={sending} onClick={() => openForm(false)}>Cancel</button>
          </div>
        </form>
      )}
      <p role="status">{message}</p>

      <h2>Invitations</h2>
      <div className="mb-4 max-w-[300px]">
        <label htmlFor="status">Status</label>
        <select id="status" value={status} onChange={(e) => setFilter('status', e.target.value)}>
          <option value="">All</option>
          {Object.entries(STATUSES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
        </select>
      </div>
      {data.items.length === 0 && <p>No invitations.</p>}
      {data.items.length > 0 && (
        <div className="overflow-x-auto">
          <table>
            <thead><tr><th>Name</th><th>Invited</th><th>By</th><th>Status</th></tr></thead>
            <tbody>
              {data.items.map((i) => {
                // The server marks old invitations as expired only once a day.
                const waiting = i.status === 'PENDING' && new Date(i.expires_at) > now
                return (
                  <tr key={i.id}>
                    <td><Link to={`/users/${i.invitee.id}`}>{i.invitee.name}</Link></td>
                    <td className="whitespace-nowrap">{formatDay(i.invited_at)}</td>
                    <td>{i.invited_by.name}</td>
                    <td>
                      {i.status === 'PENDING' && !waiting ? STATUSES.EXPIRED : STATUSES[i.status]}
                      {waiting && <div className="text-sm text-muted">until {formatDay(i.expires_at)}</div>}
                      {i.responded_at && <div className="text-sm text-muted">{formatDay(i.responded_at)}</div>}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
      {(pages > 1 || page > 1) && (
        <div className="mt-8 flex items-center justify-center gap-4">
          <button type="button" disabled={page <= 1} onClick={() => setFilter('page', page - 1)}>Previous</button>
          <span>Page {page} of {Math.max(pages, page)}</span>
          <button type="button" disabled={page >= pages} onClick={() => setFilter('page', page + 1)}>Next</button>
        </div>
      )}
    </>
  )
}
