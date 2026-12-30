import { useEffect, useState } from 'react'
import { Link, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const card = 'rounded-md border border-line bg-surface p-4'
const hint = 'mb-0 text-sm text-muted'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

export default function Announcements() {
  const { me } = useOutletContext()
  const canPost = me?.has_announcement_permission || me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR')
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api('GET', `/announcements?page=${page}`)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [page])

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  const pages = Math.ceil(data.total / data.size)
  return (
    <>
      <title>Announcements | The Grid</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">Announcements</h1>
        {canPost && <Link className="primary" to="/manage/announcements/new">New announcement</Link>}
      </header>
      {data.items.length === 0 && <p>No announcements yet.</p>}
      <div className="grid max-w-[680px] gap-4">
        {data.items.map((a) => (
          <article key={a.id} className={card}>
            <img src={a.cover_photo || '/images/default-announcement.svg'} alt="" className="mb-4 aspect-video w-full rounded-md object-cover" />
            <h2 className="mb-1"><Link to={`/announcements/${a.id}`}>{a.title}</Link></h2>
            <p className={hint}>{formatTime(a.created_at)}, by {a.created_by.name}</p>
          </article>
        ))}
      </div>
      {pages > 1 && (
        <div className="mt-8 flex items-center justify-center gap-4">
          <button type="button" disabled={page <= 1} onClick={() => setFilter('page', page - 1)}>Previous</button>
          <span>Page {page} of {pages}</span>
          <button type="button" disabled={page >= pages} onClick={() => setFilter('page', page + 1)}>Next</button>
        </div>
      )}
    </>
  )
}
