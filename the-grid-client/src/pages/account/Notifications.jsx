import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const PATHS = { CONTEST: '/contests', SEMINAR: '/seminars', SESSION: '/sessions', ANNOUNCEMENT: '/announcements' }
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

function getPath({ type, item_type, item_id }) {
  if (item_type) return `${PATHS[item_type]}/${item_id}`
  return type === 'BAN' || type === 'UNBAN' ? '/me/bans' : null
}

export default function Notifications() {
  const { me, reloadMe } = useOutletContext()
  const signedIn = Boolean(me)
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const [sendError, setSendError] = useState('')

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    api('GET', `/me/notifications?page=${page}`)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [page, signedIn])

  async function markRead(id) {
    await (id ? api('POST', '/me/notifications/read', { ids: [id] }) : api('POST', '/me/notifications/read-all'))
    setData((old) => ({ ...old, items: old.items.map((n) => (!id || n.id === id ? { ...n, read_state: 'READ' } : n)) }))
  }

  async function handleMarkRead(id) {
    setSending(true)
    setSendError('')
    try {
      await markRead(id)
      await reloadMe() // the navbar counts the unread ones again
    } catch (e) {
      setSendError(e.message)
    }
    setSending(false)
  }

  async function handleOpen(e, notification) {
    if (notification.read_state === 'READ') return
    if (e.ctrlKey || e.metaKey || e.shiftKey) { // opens in a new tab, so this page stays
      handleMarkRead(notification.id)
      return
    }
    // Wait for it, or the navbar on the next page would still count this one.
    e.preventDefault()
    await markRead(notification.id).catch(() => {}) // the page matters more than the mark
    navigate(getPath(notification))
  }

  if (!me) return <Navigate to="/sign-in?next=/me/notifications" replace />
  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>

  const pages = Math.ceil(data.total / data.size)
  return (
    <div className="max-w-[680px]">
      <title>Notifications | The Grid</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">Notifications</h1>
        {data.total > 0 && <button type="button" disabled={sending} onClick={() => handleMarkRead()}>Mark all as read</button>}
      </header>
      {sendError && <p className="error" role="alert">{sendError}</p>}
      {data.items.length === 0 && <p>No notifications yet.</p>}
      <ul className="list-none divide-y divide-line rounded-md border border-line bg-surface pl-0 empty:hidden">
        {data.items.map((n) => {
          const path = getPath(n)
          const unread = n.read_state === 'UNREAD'
          return (
            <li key={n.id} className="flex flex-wrap items-center justify-between gap-4 p-4">
              <div className="min-w-0">
                <p className={`mb-1 ${unread ? 'font-semibold' : ''}`}>
                  {unread && <span className="status mr-2">New</span>}
                  {path ? <Link to={path} onClick={(e) => handleOpen(e, n)}>{n.message}</Link> : n.message}
                </p>
                <p className="mb-0 text-sm text-muted">{formatTime(n.created_at)}</p>
              </div>
              {unread && !path && (
                <button type="button" disabled={sending} onClick={() => handleMarkRead(n.id)}>Mark as read</button>
              )}
            </li>
          )
        })}
      </ul>
      {pages > 1 && (
        <div className="mt-8 flex items-center justify-center gap-4">
          <button type="button" disabled={page <= 1} onClick={() => setParams({ page: page - 1 })}>Previous</button>
          <span>Page {page} of {pages}</span>
          <button type="button" disabled={page >= pages} onClick={() => setParams({ page: page + 1 })}>Next</button>
        </div>
      )}
    </div>
  )
}
