import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { api } from '../../api'

const card = 'rounded-md border border-line bg-surface p-4'
const cardTitle = 'mb-1 font-semibold'
const hint = 'mb-0 text-sm text-muted'
const sectionHeader = 'mt-8 flex items-baseline justify-between gap-4'
const grid = 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'

const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

// A date without a time is read as UTC, so it must be shown as UTC to stay the same day.
function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { ...day, timeZone: 'UTC' })
}

export default function Home() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    Promise.all([
      api('GET', '/announcements?size=3'),
      api('GET', '/contests?upcoming=true&size=3'),
      api('GET', '/seminars?upcoming=true&size=3'),
    ])
      .then(([announcements, contests, seminars]) => {
        if (ignore) return
        setData({ announcements: announcements.items, contests: contests.items, seminars: seminars.items })
        setError('')
      })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [])

  return (
    <>
      <title>The Grid</title>
      <h1>The Grid</h1>
      <p>The programming club's contests, seminars and sessions.</p>

      {error && <p className="error" role="alert">{error}</p>}
      {!data && !error && <p>Loading...</p>}
      {data && (
        <>
          <div className={sectionHeader}>
            <h2>Announcements</h2>
            <Link to="/announcements">All announcements</Link>
          </div>
          {data.announcements.length === 0 && <p>No announcements yet.</p>}
          <div className={grid}>
            {data.announcements.map((a) => (
              <article key={a.id} className={card}>
                <h3 className={cardTitle}><Link to={`/announcements/${a.id}`}>{a.title}</Link></h3>
                <p className={hint}>{formatTime(a.created_at)}, by {a.created_by.name}</p>
              </article>
            ))}
          </div>

          <div className={sectionHeader}>
            <h2>Upcoming contests</h2>
            <Link to="/contests">All contests</Link>
          </div>
          {data.contests.length === 0 && <p>No upcoming contests.</p>}
          <div className={grid}>
            {data.contests.map((c) => (
              <article key={c.id} className={card}>
                <h3 className={cardTitle}><Link to={`/contests/${c.id}`}>{c.title}</Link></h3>
                <p className={hint}>{c.start_time ? formatTime(c.start_time) : formatDate(c.contest_date)}</p>
                {c.host_university && <p className={hint}>Hosted by {c.host_university}</p>}
              </article>
            ))}
          </div>

          <div className={sectionHeader}>
            <h2>Upcoming seminars</h2>
            <Link to="/seminars">All seminars</Link>
          </div>
          {data.seminars.length === 0 && <p>No upcoming seminars.</p>}
          <div className={grid}>
            {data.seminars.map((s) => (
              <article key={s.id} className={card}>
                <h3 className={cardTitle}><Link to={`/seminars/${s.id}`}>{s.title}</Link></h3>
                <p className={hint}>{formatTime(s.start_time)}</p>
                <p className={hint}>Room {s.room}</p>
              </article>
            ))}
          </div>
        </>
      )}
    </>
  )
}
