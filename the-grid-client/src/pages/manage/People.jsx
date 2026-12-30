import { Fragment, useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const ROLES = { STUDENT: 'Student', ADVISOR: 'Advisor', MANAGER: 'Manager', EXECUTIVE: 'Executive', TRAINER: 'Trainer' }
const GENDERS = { MALE: 'Male', FEMALE: 'Female' }
const LOSES = {
  EXECUTIVE: ' They also lose the items and the announcement permission given to them.',
  TRAINER: ' They also lose the sessions given to them.',
}
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatDay(value) {
  return new Date(value).toLocaleDateString('en-GB', day)
}

function roleName({ role, trainer_type }) {
  return trainer_type === 'EXTERNAL' ? 'External Trainer' : ROLES[role]
}

export default function People() {
  const { me, reloadMe } = useOutletContext()
  const isAdvisor = Boolean(me?.roles.some((r) => r.role === 'ADVISOR'))
  const isManager = isAdvisor || Boolean(me?.roles.some((r) => r.role === 'MANAGER'))
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const q = params.get('q') ?? ''
  const role = params.get('role') ?? ''
  const [data, setData] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads the list and the history again
  const [open, setOpen] = useState(null) // the user whose details are shown
  const [history, setHistory] = useState(null) // { userId, roles }
  const [adding, setAdding] = useState(false)
  const [asking, setAsking] = useState(null) // the change being confirmed: { text, button, color, path, body, done }
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const query = new URLSearchParams({ page, size: 20 })
  if (q) query.set('q', q)
  if (role) query.set('role', role)
  const path = `/users?${query}`

  useEffect(() => {
    if (!isManager) return
    let ignore = false
    api('GET', path)
      .then((result) => { if (!ignore) { setData(result); setLoadError('') } })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [isManager, path, version])

  useEffect(() => {
    if (!open) return
    let ignore = false
    api('GET', `/user-roles?user_id=${open}&active_only=false&size=100`)
      .then((result) => { if (!ignore) setHistory({ userId: open, roles: result.items }) })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [open, version])

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
    show(null)
  }

  function show(userId) {
    setOpen(userId)
    setAsking(null)
    setError('')
    setMessage('')
  }

  async function send(url, body, done) {
    setSending(true)
    setError('')
    setMessage('')
    let ok = true
    try {
      await api('POST', url, body)
      setMessage(done)
      if (open === me.id) await reloadMe() // the user changed their own roles
    } catch (e) {
      ok = false
      setError(e.message)
    }
    setVersion((v) => v + 1) // also after an error: someone else may have changed the roles
    setAsking(null)
    setSending(false)
    return ok
  }

  async function handleAdd(e) {
    e.preventDefault()
    const { email, name, gender, phone_number, room_number } = e.currentTarget.elements
    const body = {
      email: email.value.trim(),
      name: name.value.trim(),
      gender: gender.value,
      phone_number: phone_number.value.trim() || null,
      room_number: room_number.value.trim() || null,
    }
    if (await send('/advisors/new', body, `${body.name} is an Advisor now. They sign in with Google as ${body.email}.`)) setAdding(false)
  }

  function askToAdd(user, newRole, url) {
    setAsking({
      text: `Make ${user.name} ${newRole === 'MANAGER' ? 'the' : 'an'} ${ROLES[newRole]}?`,
      button: 'Yes, give the role',
      color: 'yes',
      path: url,
      body: { user_id: user.id },
      done: `${user.name} is ${newRole === 'MANAGER' ? 'the' : 'an'} ${ROLES[newRole]} now.`,
    })
  }

  function askToRemove(user, row) {
    const leaving = row.role === 'ADVISOR' && user.id === me.id
    setAsking({
      text: leaving
        ? "Stop being an Advisor? Only another Advisor can make you one again."
        : `Remove the ${ROLES[row.role]} role from ${user.name}?${LOSES[row.role] ?? ''}`,
      button: leaving ? 'Yes, leave' : 'Yes, remove it',
      color: 'no',
      path: leaving ? '/advisors/leave' : `/user-roles/${row.id}/remove`,
      done: `${user.name} is no longer ${row.role === 'MANAGER' ? 'the' : row.role === 'TRAINER' ? 'a' : 'an'} ${ROLES[row.role]}.`,
    })
  }

  if (!me) return <Navigate to="/sign-in?next=/manage/people" replace />
  if (!isManager) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (!data) return loadError ? <p className="error" role="alert">{loadError}</p> : <p>Loading...</p>

  const pages = Math.ceil(data.total / data.size)
  return (
    <>
      <title>People | The Grid</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">People</h1>
        {isAdvisor && !adding && (
          <button type="button" className="primary" onClick={() => { setAdding(true); show(null) }}>New Advisor</button>
        )}
      </header>

      {adding && (
        <form className="mb-8 grid max-w-[680px] gap-4" onSubmit={handleAdd}>
          <h2 className="mb-0">New Advisor</h2>
          <p className="mb-0">For someone without an account. If they have one, find them below and give them the role.</p>
          <div className="grid gap-4" inert={sending}>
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
              <label htmlFor="phone_number">Phone number (optional)</label>
              <input id="phone_number" name="phone_number" type="tel" maxLength={20} />
            </div>
            <div>
              <label htmlFor="room_number">Room (optional)</label>
              <input id="room_number" name="room_number" maxLength={30} />
            </div>
          </div>
          {!open && error && <p className="error mb-0" role="alert">{error}</p>}
          <div className="flex gap-4">
            <button className="primary" disabled={sending}>{sending ? 'Saving...' : 'Create Advisor'}</button>
            <button type="button" disabled={sending} onClick={() => { setAdding(false); setError('') }}>Cancel</button>
          </div>
        </form>
      )}

      <div className="mb-4 grid items-end gap-4 sm:grid-cols-2">
        <form className="flex items-end gap-2" onSubmit={(e) => { e.preventDefault(); setFilter('q', e.currentTarget.elements.q.value.trim()) }}>
          <div className="min-w-0 grow">
            <label htmlFor="q">Name, email or Student ID</label>
            <input id="q" name="q" type="search" defaultValue={q} maxLength={100} />
          </div>
          <button>Search</button>
        </form>
        <div>
          <label htmlFor="role">Role</label>
          <select id="role" value={role} onChange={(e) => setFilter('role', e.target.value)}>
            <option value="">All</option>
            {Object.entries(ROLES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
          </select>
        </div>
      </div>
      <p role="status">{message}</p>
      {loadError && <p className="error" role="alert">{loadError}</p>}
      <p className="text-muted">{data.total} {data.total === 1 ? 'person' : 'people'}</p>

      {data.items.length > 0 && (
        <div className="relative overflow-x-auto">
          <table>
            <thead>
              <tr><th>Name</th><th>Email</th><th>Student ID</th><th>Roles</th><th><span className="sr-only">Actions</span></th></tr>
            </thead>
            <tbody>
              {data.items.map((u) => {
                const has = (name) => u.roles.some((r) => r.role === name)
                return (
                  <Fragment key={u.id}>
                    <tr>
                      <td><Link to={`/users/${u.id}`}>{u.name}</Link></td>
                      <td>{u.email}</td>
                      <td>{u.student_profile?.student_id}</td>
                      <td>{u.roles.map(roleName).join(', ')}</td>
                      <td className="text-right">
                        <button type="button" aria-expanded={open === u.id} onClick={() => show(open === u.id ? null : u.id)}>Details</button>
                      </td>
                    </tr>
                    {open === u.id && (
                      <tr>
                        <td colSpan={5}>
                          <dl className="mb-4 grid gap-x-4 gap-y-2 sm:grid-cols-[160px_1fr]">
                            {[
                              ['Phone', u.phone_number],
                              ['Joined', formatDay(u.created_at)],
                              ['Codeforces', u.student_profile?.codeforces_handle ?? u.external_trainer_profile?.codeforces_profile],
                              ['Vjudge', u.student_profile?.vjudge_handle],
                              ['Organization', u.external_trainer_profile?.organization],
                              ['University', u.external_trainer_profile?.university_name],
                              ['Room', u.advisor_profile?.room_number],
                            ].filter(([, value]) => value).map(([label, value]) => (
                              <Fragment key={label}>
                                <dt className="text-muted">{label}</dt>
                                <dd className="wrap-anywhere">{value}</dd>
                              </Fragment>
                            ))}
                          </dl>
                          <h2 className="mb-2 text-base">Roles</h2>
                          {history?.userId !== u.id && !error && <p>Loading...</p>}
                          {history?.userId === u.id && history.roles.map((r) => (
                            <div key={r.id} className="mb-2 flex flex-wrap items-center gap-4">
                              <span>
                                <strong>{roleName(r)}</strong> since {formatDay(r.assigned_at)}
                                {r.assigned_by && `, given by ${r.assigned_by.name}`}
                                {r.removed_at && `, removed ${formatDay(r.removed_at)}`}
                              </span>
                              {!r.removed_at && (r.role === 'TRAINER' || (isAdvisor && r.role !== 'STUDENT')) && (
                                <button type="button" disabled={sending} onClick={() => askToRemove(u, r)}>
                                  {r.role === 'ADVISOR' && u.id === me.id ? 'Leave' : `Remove ${ROLES[r.role]}`}
                                </button>
                              )}
                            </div>
                          ))}
                          {isAdvisor && (
                            <div className="mt-4 mb-4 flex flex-wrap gap-2">
                              {has('STUDENT') && !has('MANAGER') && !has('EXECUTIVE') && (
                                <>
                                  <button type="button" disabled={sending} onClick={() => askToAdd(u, 'MANAGER', '/managers')}>Make Manager</button>
                                  <button type="button" disabled={sending} onClick={() => askToAdd(u, 'EXECUTIVE', '/executives')}>Make Executive</button>
                                </>
                              )}
                              {!has('ADVISOR') && <button type="button" disabled={sending} onClick={() => askToAdd(u, 'ADVISOR', '/advisors')}>Make Advisor</button>}
                            </div>
                          )}
                          {asking && (
                            <div>
                              <p>{asking.text}</p>
                              <div className="mb-4 flex flex-wrap gap-4">
                                <button type="button" className={asking.color} disabled={sending} onClick={() => send(asking.path, asking.body, asking.done)}>{asking.button}</button>
                                <button type="button" disabled={sending} onClick={() => setAsking(null)}>Go back</button>
                              </div>
                            </div>
                          )}
                          {error && <p className="error" role="alert">{error}</p>}
                        </td>
                      </tr>
                    )}
                  </Fragment>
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
