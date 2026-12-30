import { Fragment, useEffect, useState } from 'react'
import { Navigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const ACTIONS = { CREATE: 'Created', UPDATE: 'Changed', DELETE: 'Deleted' }
// The server's table names
const THINGS = {
  advisor_profiles: 'Advisor profile',
  announcement_permissions: 'Announcement permission',
  announcements: 'Announcement',
  bans: 'Ban',
  club_info: 'Club details',
  contests: 'Contest',
  external_trainer_profiles: 'External Trainer profile',
  hall_of_fame_entries: 'Hall of Fame entry',
  history_entries: 'Past contest',
  payments: 'Payment',
  registration_forms: 'Registration form',
  registrations: 'Registration',
  scopes: 'Item given to someone',
  semesters: 'Semester',
  seminars: 'Seminar',
  session_enrollments: 'Enrollment',
  session_materials: 'Session material',
  sessions: 'Session',
  student_profiles: 'Student profile',
  trainer_invitations: 'Trainer invitation',
  user_roles: 'Role',
  users: 'User',
}
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

function show(value) {
  if (value === null || value === '') return '(empty)'
  return typeof value === 'string' ? value : JSON.stringify(value)
}

export default function AuditLog() {
  const { me } = useOutletContext()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const from = params.get('from') ?? '' // days, as 2027-01-05
  const to = params.get('to') ?? ''
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [open, setOpen] = useState(null) // the row whose details are shown

  const query = new URLSearchParams({ page })
  for (const name of ['action', 'entity_type', 'entity_id', 'actor_id']) {
    if (params.get(name)) query.set(name, params.get(name))
  }
  // The user's own days: from the start of the first one to the end of the last one
  const since = new Date(`${from}T00:00`)
  const until = new Date(`${to}T00:00`)
  until.setDate(until.getDate() + 1)
  if (!Number.isNaN(since.getTime())) query.set('since', since.toISOString())
  if (!Number.isNaN(until.getTime())) query.set('until', until.toISOString())
  const path = `/audit-logs?${query}`

  useEffect(() => {
    if (!isManager) return
    let ignore = false
    api('GET', path)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [isManager, path])

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    if (name === 'entity_type') next.delete('entity_id') // an id belongs to one kind
    setParams(next)
    setOpen(null)
  }

  if (!me) return <Navigate to="/sign-in?next=/manage/audit-log" replace />
  if (!isManager) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (!data) return error ? <p className="error" role="alert">{error}</p> : <p>Loading...</p>

  const pages = Math.ceil(data.total / data.size)
  return (
    <>
      <title>Audit log | The Grid</title>
      <h1>Audit log</h1>
      <p>Every change that a signed-in person made, newest first.</p>
      <div className="mb-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="action">Change</label>
          <select id="action" value={params.get('action') ?? ''} onChange={(e) => setFilter('action', e.target.value)}>
            <option value="">All</option>
            {Object.entries(ACTIONS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="entity_type">What</label>
          <select id="entity_type" value={params.get('entity_type') ?? ''} onChange={(e) => setFilter('entity_type', e.target.value)}>
            <option value="">All</option>
            {Object.entries(THINGS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="from">From</label>
          <input id="from" type="date" value={from} max={to || undefined} onChange={(e) => setFilter('from', e.target.value)} />
        </div>
        <div>
          <label htmlFor="to">To</label>
          <input id="to" type="date" value={to} min={from || undefined} onChange={(e) => setFilter('to', e.target.value)} />
        </div>
      </div>
      {params.size > 0 && (
        <p className="flex flex-wrap items-center gap-4">
          {params.get('actor_id') && <span>Only changes by one person.</span>}
          {params.get('entity_id') && <span>Only changes of {THINGS[params.get('entity_type')]} {params.get('entity_id')}.</span>}
          <button type="button" onClick={() => { setParams({}); setOpen(null) }}>Clear the filters</button>
        </p>
      )}
      {error && <p className="error" role="alert">{error}</p>}
      {!error && data.items.length === 0 && <p>No changes.</p>}
      {!error && data.items.length > 0 && (
        <div className="relative overflow-x-auto">
          <table>
            <thead>
              <tr><th>When</th><th>Who</th><th>Change</th><th>What</th><th><span className="sr-only">Actions</span></th></tr>
            </thead>
            <tbody>
              {data.items.map((row) => {
                const thing = `${THINGS[row.entity_type] ?? row.entity_type} ${row.entity_id}`
                return (
                  <Fragment key={row.id}>
                    <tr>
                      <td className="whitespace-nowrap">{formatTime(row.created_at)}</td>
                      <td>{row.actor.name}</td>
                      <td>{ACTIONS[row.action]}</td>
                      <td>{thing}</td>
                      <td className="text-right">
                        <button type="button" aria-expanded={open === row.id} onClick={() => setOpen(open === row.id ? null : row.id)}>Details</button>
                      </td>
                    </tr>
                    {open === row.id && (
                      <tr>
                        <td colSpan={5}>
                          <dl className="mb-4 grid gap-x-4 gap-y-2 sm:grid-cols-[200px_1fr]">
                            {Object.entries(row.details ?? {}).map(([field, value]) => (
                              <Fragment key={field}>
                                <dt className="wrap-anywhere text-muted">{field.replaceAll('_', ' ')}</dt>
                                <dd className="wrap-anywhere whitespace-pre-line">
                                  {value && typeof value === 'object' && 'old' in value && 'new' in value ? (
                                    <><del>{show(value.old)}</del> <ins className="no-underline">→ {show(value.new)}</ins></>
                                  ) : show(value)}
                                </dd>
                              </Fragment>
                            ))}
                          </dl>
                          {!row.details && <p>No more details are kept for this change.</p>}
                          <div className="flex flex-wrap gap-2">
                            <button type="button" onClick={() => { setParams({ actor_id: row.actor.id }); setOpen(null) }}>Everything by {row.actor.name}</button>
                            <button type="button" onClick={() => { setParams({ entity_type: row.entity_type, entity_id: row.entity_id }); setOpen(null) }}>Everything about {thing}</button>
                          </div>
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
