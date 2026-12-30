import { useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext, useParams, useSearchParams } from 'react-router'
import { api } from '../../api'

const PATHS = { CONTEST: 'contests', SEMINAR: 'seminars', SESSION: 'sessions' }
const ITEMS = { CONTEST: 'Contest', SEMINAR: 'Seminar', SESSION: 'Session' }
const SYSTEM = { CONTEST_PASSWORD: 'Automatic: contest password', RULE_BOOK: 'Automatic: rule book' }
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

export default function Emails() {
  const { me } = useOutletContext()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const { id } = useParams() // none for the list
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const itemType = params.get('item_type') ?? ''
  const [loaded, setLoaded] = useState(null) // { path, result }
  const [error, setError] = useState('')

  const path = id ? `/emails/${id}` : `/emails?page=${page}${itemType && `&item_type=${encodeURIComponent(itemType)}`}`

  useEffect(() => {
    if (!isManager) return
    let ignore = false
    api('GET', path)
      .then((result) => { if (!ignore) { setLoaded({ path, result }); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [isManager, path])

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  if (!me) return <Navigate to={`/sign-in?next=/manage/emails${id ? `/${id}` : ''}`} replace />
  if (!isManager) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (error) return <p className="error" role="alert">{error}</p>
  // The list and one email share this page, so an answer for the other one must not be shown.
  if (loaded?.path !== path) return <p>Loading...</p>

  const data = loaded.result
  if (id) {
    return (
      <div className="max-w-[680px]">
        <title>{`${data.subject} | The Grid`}</title>
        <h1>{data.subject}</h1>
        <dl className="mb-4 grid grid-cols-[80px_1fr] gap-x-4 gap-y-2">
          <dt className="text-muted">To</dt>
          <dd className="wrap-anywhere">{data.recipient_email}</dd>
          <dt className="text-muted">Sent</dt>
          <dd>{formatTime(data.sent_at)}</dd>
          <dt className="text-muted">By</dt>
          <dd>{data.sent_by?.name ?? SYSTEM[data.system_email_kind]}</dd>
          {data.item_type && (
            <>
              <dt className="text-muted">About</dt>
              <dd><Link to={`/${PATHS[data.item_type]}/${data.item_id}`}>{ITEMS[data.item_type]}</Link></dd>
            </>
          )}
        </dl>
        <pre className="font-sans text-base wrap-anywhere whitespace-pre-wrap">{data.body}</pre>
        <Link className="button" to="/manage/emails">All emails</Link>
      </div>
    )
  }

  const pages = Math.ceil(data.total / data.size)
  return (
    <>
      <title>Emails | The Grid</title>
      <h1>Emails</h1>
      <p>Every email that went out, one row for each person.</p>
      <div className="mb-4 max-w-[300px]">
        <label htmlFor="item_type">About</label>
        <select id="item_type" value={itemType} onChange={(e) => setFilter('item_type', e.target.value)}>
          <option value="">Anything</option>
          {Object.entries(ITEMS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
        </select>
      </div>
      {data.items.length === 0 && <p>No emails.</p>}
      {data.items.length > 0 && (
        <div className="overflow-x-auto">
          <table>
            <thead><tr><th>Sent</th><th>Subject</th><th>To</th><th>By</th></tr></thead>
            <tbody>
              {data.items.map((e) => (
                <tr key={e.id}>
                  <td className="whitespace-nowrap">{formatTime(e.sent_at)}</td>
                  <td><Link to={`/manage/emails/${e.id}`}>{e.subject}</Link></td>
                  <td>{e.recipient_email}</td>
                  <td>{e.sent_by?.name ?? SYSTEM[e.system_email_kind]}</td>
                </tr>
              ))}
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
