import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { api } from '../../api'

const TYPES = {
  WEEKLY: 'Weekly',
  MONTHLY: 'Monthly',
  BATTLE_OF_INTELLECTS: 'Battle of Intellects',
  SELECTION: 'Selection',
  SESSION_SPECIFIC: 'Session specific',
  LONG: 'Long',
}
const card = 'rounded-md border border-line bg-surface p-4'
const hint = 'mb-0 text-sm text-muted'
const grid = 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

// A date without a time is read as UTC, so it must be shown as UTC to stay the same day.
function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { ...day, timeZone: 'UTC' })
}

export default function Contests() {
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const finished = params.get('upcoming') === 'false'
  const category = params.get('category') ?? ''
  const type = category === 'EXTERNAL' ? '' : (params.get('type') ?? '') // only internal contests have a type
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  const query = new URLSearchParams({ upcoming: !finished, page, size: 12 })
  if (category) query.set('category', category)
  if (type) query.set('internal_type', type)
  const path = `/contests?${query}`

  useEffect(() => {
    let ignore = false
    api('GET', path)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [path])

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
      <title>Contests | The Grid</title>
      <h1>Contests</h1>
      <div className="mb-8 grid gap-4 sm:grid-cols-3">
        <div>
          <label htmlFor="upcoming">Show</label>
          <select id="upcoming" value={finished ? 'false' : ''} onChange={(e) => setFilter('upcoming', e.target.value)}>
            <option value="">Upcoming</option>
            <option value="false">Finished</option>
          </select>
        </div>
        <div>
          <label htmlFor="category">Category</label>
          <select id="category" value={category} onChange={(e) => setFilter('category', e.target.value)}>
            <option value="">All</option>
            <option value="INTERNAL">Internal</option>
            <option value="EXTERNAL">External</option>
          </select>
        </div>
        {category !== 'EXTERNAL' && (
          <div>
            <label htmlFor="type">Type</label>
            <select id="type" value={type} onChange={(e) => setFilter('type', e.target.value)}>
              <option value="">All</option>
              {Object.entries(TYPES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </div>
        )}
      </div>

      {error && <p className="error" role="alert">{error}</p>}
      {!data && !error && <p>Loading...</p>}
      {data && !error && (
        <>
          {data.items.length === 0 && <p>No contests found.</p>}
          <div className={grid}>
            {data.items.map((c) => (
              <article key={c.id} className={card}>
                <img src={c.cover_photo || '/images/default-contest.svg'} alt="" className="mb-4 aspect-video w-full rounded-md object-cover" />
                <h2 className="mb-1"><Link to={`/contests/${c.id}`}>{c.title}</Link></h2>
                <p className={hint}>{c.start_time ? formatTime(c.start_time) : formatDate(c.contest_date)}</p>
                {c.host_university && <p className={hint}>Hosted by {c.host_university}</p>}
                <p className="mt-2 mb-0 flex flex-wrap gap-2">
                  <span className="status">{c.category === 'EXTERNAL' ? 'External' : TYPES[c.internal_type]}</span>
                  {c.fee_type && <span className="status">{c.fee_type === 'PAID' ? 'Paid entry' : 'Free'}</span>}
                  {c.is_published === false && <span className="status">Draft</span>}
                </p>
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
