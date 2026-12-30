import { useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const PATHS = { CONTEST: 'contests', SEMINAR: 'seminars', SESSION: 'sessions' }
const ITEMS = { CONTEST: 'Contest', SEMINAR: 'Seminar', SESSION: 'Session' }
const ROLES = { EXECUTIVE: 'Executive', TRAINER: 'Trainer' }
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

export default function Scopes() {
  const { me } = useOutletContext()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const targetType = params.get('target_type') ?? ''
  const all = params.get('all') === '1' // also the ones that are over
  const [now] = useState(() => new Date())
  const [data, setData] = useState(null) // { list, names, permissions, executives, trainers }
  const [loadError, setLoadError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads everything again
  const [adding, setAdding] = useState('') // 'item', 'permission', or '' when no form is open
  const [role, setRole] = useState('EXECUTIVE')
  const [type, setType] = useState('CONTEST')
  const [items, setItems] = useState(null) // { type, items }
  const [asking, setAsking] = useState('') // what is being taken away, as `scope-5` or `permission-5`
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const query = new URLSearchParams({ page, active_only: !all })
  if (targetType) query.set('target_type', targetType)
  const path = `/scopes?${query}`

  useEffect(() => {
    if (!isManager) return
    let ignore = false
    async function load() {
      // shortcut: at most 100 Executives and 100 Trainers can be chosen, add a search if the club has more
      const [list, permissions, executives, trainers] = await Promise.all([
        api('GET', path),
        api('GET', '/announcement-permissions'),
        api('GET', '/users?role=EXECUTIVE&size=100'),
        api('GET', '/users?role=TRAINER&size=100'),
      ])
      // A scope has only its item's id.
      const targets = [...new Set(list.items.map((s) => `/${PATHS[s.target_type]}/${s.target_id}`))]
      const names = await Promise.all(targets.map((target) => api('GET', target).then((item) => [target, item.title ?? item.name])))
      return { list, names: Object.fromEntries(names), permissions, executives: executives.items, trainers: trainers.items }
    }
    load()
      .then((result) => { if (!ignore) { setData(result); setLoadError('') } })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [isManager, path, version])

  useEffect(() => {
    if (adding !== 'item') return
    let ignore = false
    // shortcut: only the newest 100 contests or seminars can be chosen, add a search if older ones are needed
    api('GET', `/${PATHS[type]}?size=100`)
      .then((result) => { if (!ignore) setItems({ type, items: result.items }) })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [adding, type])

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  function openForm(name) {
    setAdding(name)
    setAsking('')
    setError('')
    setMessage('')
  }

  async function send(url, body, done) {
    setSending(true)
    setError('')
    setMessage('')
    try {
      await api('POST', url, body)
      setAdding('')
      setMessage(done)
    } catch (e) {
      setError(e.message)
    }
    setVersion((v) => v + 1) // also after an error: someone else may have changed it
    setAsking('')
    setSending(false)
  }

  function handleGive(e) {
    e.preventDefault()
    const { user_id, target_id, expires_at } = e.currentTarget.elements
    const name = (select) => select.selectedOptions[0].text
    send(
      '/scopes',
      {
        user_id: Number(user_id.value),
        role,
        target_type: type,
        target_id: Number(target_id.value),
        expires_at: expires_at.value ? new Date(expires_at.value).toISOString() : null,
      },
      `${name(user_id)} can manage ${name(target_id)} now.`,
    )
  }

  function handlePermission(e) {
    e.preventDefault()
    const select = e.currentTarget.elements.executive
    send('/announcement-permissions', { user_id: Number(select.value) }, `${select.selectedOptions[0].text} can post announcements now.`)
  }

  if (!me) return <Navigate to="/sign-in?next=/manage/scopes" replace />
  if (!isManager) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (!data) return <p>Loading...</p>

  const { list, names, permissions } = data
  const people = role === 'TRAINER' ? data.trainers : data.executives
  const withoutPermission = data.executives.filter((u) => !permissions.some((p) => p.user.id === u.id))
  const pages = Math.ceil(list.total / list.size)
  return (
    <>
      <title>Items and permissions | The Grid</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">Items and permissions</h1>
        {!adding && <button type="button" className="primary" onClick={() => openForm('item')}>Give an item</button>}
      </header>
      <p className="max-w-[680px]">Executives and Trainers can only manage what is given to them here.</p>

      {adding === 'item' && (
        <form className="mb-8 grid max-w-[680px] gap-4" onSubmit={handleGive}>
          <h2 className="mb-0">Give an item</h2>
          <div className="grid gap-4" inert={sending}>
            <div>
              <label htmlFor="role">To</label>
              <select id="role" value={role} onChange={(e) => { setRole(e.target.value); if (e.target.value === 'TRAINER') setType('SESSION') }}>
                {Object.entries(ROLES).map(([value, text]) => <option key={value} value={value}>{value === 'EXECUTIVE' ? 'An' : 'A'} {text}</option>)}
              </select>
            </div>
            <div>
              <label htmlFor="user_id">{ROLES[role]}</label>
              <select key={role} id="user_id" name="user_id" defaultValue="" required>
                <option value="" disabled>{people.length ? 'Choose' : `There is no ${ROLES[role]} yet`}</option>
                {people.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
              </select>
            </div>
            {role === 'EXECUTIVE' && (
              <div>
                <label htmlFor="type">Kind of item</label>
                <select id="type" value={type} onChange={(e) => setType(e.target.value)}>
                  {Object.entries(ITEMS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
                </select>
              </div>
            )}
            <div>
              <label htmlFor="target_id">{ITEMS[type]}</label>
              {items?.type === type ? (
                <select key={type} id="target_id" name="target_id" defaultValue="" required>
                  <option value="" disabled>{items.items.length ? 'Choose' : `There is no ${ITEMS[type].toLowerCase()} yet`}</option>
                  {items.items.map((item) => <option key={item.id} value={item.id}>{item.title ?? item.name}</option>)}
                </select>
              ) : (
                <select id="target_id" name="target_id" required disabled><option value="">Loading...</option></select>
              )}
            </div>
            <div>
              <label htmlFor="expires_at">Until (optional)</label>
              <input id="expires_at" name="expires_at" type="datetime-local" aria-describedby="expires_hint" />
              <p id="expires_hint" className="mt-1 mb-0 text-sm text-muted">Without a time, they keep it until you take it back.</p>
            </div>
          </div>
          {error && <p className="error mb-0" role="alert">{error}</p>}
          <div className="flex gap-4">
            <button className="primary" disabled={sending || items?.type !== type}>{sending ? 'Saving...' : 'Give the item'}</button>
            <button type="button" disabled={sending} onClick={() => openForm('')}>Cancel</button>
          </div>
        </form>
      )}
      <p role="status">{message}</p>
      {!adding && error && <p className="error" role="alert">{error}</p>}

      <section className="mb-8">
        <h2>Items</h2>
        <div className="mb-4 grid items-end gap-4 sm:grid-cols-[300px_1fr]">
          <div>
            <label htmlFor="target_type">Kind</label>
            <select id="target_type" value={targetType} onChange={(e) => setFilter('target_type', e.target.value)}>
              <option value="">All</option>
              {Object.entries(ITEMS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
            </select>
          </div>
          <label className="mb-0 flex min-h-10 items-center gap-2">
            <input type="checkbox" checked={all} onChange={(e) => setFilter('all', e.target.checked ? '1' : '')} />
            Also show the ones that are over
          </label>
        </div>
        {list.items.length === 0 && <p>Nothing has been given.</p>}
        {list.items.length > 0 && (
          <div className="relative overflow-x-auto">
            <table>
              <thead>
                <tr><th>Item</th><th>Given to</th><th>By</th><th>Until</th><th><span className="sr-only">Actions</span></th></tr>
              </thead>
              <tbody>
                {list.items.map((s) => {
                  const target = `/${PATHS[s.target_type]}/${s.target_id}`
                  const expired = s.expires_at && new Date(s.expires_at) <= now
                  return (
                    <tr key={s.id}>
                      <td><Link to={target}>{names[target]}</Link> <span className="status">{ITEMS[s.target_type]}</span></td>
                      <td>{s.user.name}<div className="text-sm text-muted">{ROLES[s.role]}</div></td>
                      <td>{s.granted_by.name}<div className="text-sm whitespace-nowrap text-muted">{formatTime(s.granted_at)}</div></td>
                      <td className="whitespace-nowrap">
                        {s.removed_at ? `Ended ${formatTime(s.removed_at)}` : s.expires_at ? `${expired ? 'Ended ' : ''}${formatTime(s.expires_at)}` : 'No end'}
                      </td>
                      <td>
                        {!s.removed_at && !expired && (
                          <div className="flex flex-wrap items-center justify-end gap-2">
                            {asking === `scope-${s.id}` ? (
                              <>
                                <span>Take {names[target]} back from {s.user.name}?</span>
                                <button type="button" className="no" disabled={sending} onClick={() => send(`/scopes/${s.id}/remove`, undefined, `${s.user.name} can't manage ${names[target]} any more.`)}>Yes, take it back</button>
                                <button type="button" disabled={sending} onClick={() => setAsking('')}>Go back</button>
                              </>
                            ) : (
                              <button type="button" disabled={sending} onClick={() => setAsking(`scope-${s.id}`)}>Take back</button>
                            )}
                          </div>
                        )}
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
      </section>

      <section className="max-w-[680px]">
        <h2>Who can post announcements</h2>
        <p>The Manager and Advisors always can. Executives can when you allow it, but only on the website, not by email.</p>
        {permissions.length === 0 && <p>No Executive can.</p>}
        {permissions.map((p) => (
          <div key={p.id} className="mb-4 flex flex-wrap items-center gap-4">
            <span><strong>{p.user.name}</strong>, allowed by {p.granted_by.name}</span>
            {asking === `permission-${p.id}` ? (
              <>
                <button type="button" className="no" disabled={sending} onClick={() => send(`/announcement-permissions/${p.id}/revoke`, undefined, `${p.user.name} can't post announcements any more.`)}>Yes, take it back</button>
                <button type="button" disabled={sending} onClick={() => setAsking('')}>Go back</button>
              </>
            ) : (
              <button type="button" disabled={sending} onClick={() => setAsking(`permission-${p.id}`)}>Take back</button>
            )}
          </div>
        ))}
        {adding === 'permission' ? (
          <form className="grid gap-4" onSubmit={handlePermission}>
            <div>
              <label htmlFor="executive">Executive</label>
              <select id="executive" name="executive" defaultValue="" required>
                <option value="" disabled>Choose</option>
                {withoutPermission.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
              </select>
            </div>
            {error && <p className="error mb-0" role="alert">{error}</p>}
            <div className="flex gap-4">
              <button className="primary" disabled={sending}>{sending ? 'Saving...' : 'Allow'}</button>
              <button type="button" disabled={sending} onClick={() => openForm('')}>Cancel</button>
            </div>
          </form>
        ) : (
          withoutPermission.length > 0 && <button type="button" onClick={() => openForm('permission')}>Allow an Executive</button>
        )}
      </section>
    </>
  )
}
