import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api } from '../../api'

const card = 'rounded-md border border-line bg-surface p-4'
const hint = 'mb-0 text-sm text-muted'
const grid = 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

export default function Seminars() {
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const past = params.get('upcoming') === 'false'
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api('GET', `/seminars?upcoming=${!past}&page=${page}&size=12`)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [past, page])

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  const pages = data ? Math.ceil(data.total / data.size) : 0
  return (
    <>
      <title>Seminars | The Grid</title>
      <h1>Seminars</h1>
      <div className="mb-8 grid gap-4 sm:grid-cols-3">
        <div>
          <label htmlFor="upcoming">Show</label>
          <select id="upcoming" value={past ? 'false' : ''} onChange={(e) => setFilter('upcoming', e.target.value)}>
            <option value="">Upcoming</option>
            <option value="false">Past</option>
          </select>
        </div>
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {!data && !error && <p>Loading...</p>}
      {data && !error && (
        <>
          {data.items.length === 0 && <p>No seminars found.</p>}
          <div className={grid}>
            {data.items.map((s) => (
              <article key={s.id} className={card}>
                <img src={s.cover_photo || '/images/default-seminar.svg'} alt="" className="mb-4 aspect-video w-full rounded-md object-cover" />
                <h2 className="mb-1"><Link to={`/seminars/${s.id}`}>{s.title}</Link></h2>
                <p className={hint}>{formatTime(s.start_time)}</p>
                <p className={hint}>Room {s.room}</p>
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
      )}
    </>
  )
}
