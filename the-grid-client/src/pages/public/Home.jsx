import { useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router'
import { api } from '../../api'

const card = 'relative rounded-md border border-line bg-surface p-4 hover:border-control hover:bg-hover'
const cardLink = 'no-underline after:absolute after:inset-0 hover:text-ink' // makes the whole card clickable
const hint = 'mb-0 text-sm text-muted'
const sectionHeader = 'mb-4 flex items-baseline justify-between gap-4'

// The letter G, drawn as squares on a grid
const LOGO = ['.###.', '#....', '#.###', '#...#', '.###.']

const EXPLORE = [
  { to: '/contests', title: 'Compete', text: 'Weekly and monthly contests for every level.', icon: 'M7 4h10v5a5 5 0 0 1-10 0V4M7 6H4a3 3 0 0 0 3 4M17 6h3a3 3 0 0 1-3 4M12 14v4M8 20h8' },
  { to: '/sessions', title: 'Learn', text: 'Classes with Trainers, from beginner to advanced.', icon: 'M12 6c-2-2-5-2-9-2v14c4 0 7 0 9 2 2-2 5-2 9-2V4c-4 0-7 0-9 2v14' },
  { to: '/seminars', title: 'Listen', text: 'Talks by people who have been there.', icon: 'M4 5h16v11H9l-5 4V5M8 9h8M8 12h5' },
  { to: '/rankings', title: 'Climb', text: 'See who solved the most this month.', icon: 'M5 20v-6M12 20V4M19 20v-9' },
]

const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

function daysUntil(date, now) {
  if (date <= now) return date.toDateString() === now.toDateString() ? 'Today' : 'On now'
  const days = Math.round((new Date(date).setHours(0, 0, 0, 0) - new Date(now).setHours(0, 0, 0, 0)) / 86400000)
  return ['Today', 'Tomorrow'][days] ?? `In ${days} days`
}

export default function Home() {
  const { me } = useOutletContext()
  const [now] = useState(() => new Date())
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

  const isStudent = me?.roles.some((r) => r.role === 'STUDENT')
  const events = data && [
    {
      title: 'Upcoming contests',
      all: ['/contests', 'All contests'],
      empty: 'No upcoming contests. New ones are on the way.',
      items: data.contests.map((c) => ({
        id: c.id,
        to: `/contests/${c.id}`,
        title: c.title,
        // An external contest has only a day. With a time added, it is read as the user's own day.
        date: new Date(c.start_time ?? `${c.contest_date}T00:00`),
        hasTime: Boolean(c.start_time),
        place: c.host_university && `Hosted by ${c.host_university}`,
      })),
    },
    {
      title: 'Upcoming seminars',
      all: ['/seminars', 'All seminars'],
      empty: 'No upcoming seminars. Check back soon.',
      items: data.seminars.map((s) => ({
        id: s.id,
        to: `/seminars/${s.id}`,
        title: s.title,
        date: new Date(s.start_time),
        hasTime: true,
        place: `Room ${s.room}`,
      })),
    },
  ]

  return (
    <>
      <title>The Grid</title>
      <section className="mb-8 flex items-center justify-between gap-8 rounded-md border border-line bg-surface p-6 sm:p-8">
        <div className="max-w-[560px]">
          <h1 className="sm:text-4xl">{me ? `Hi, ${me.name}!` : 'Welcome to The Grid'}</h1>
          <p className="mb-6 text-muted sm:text-lg">
            {me
              ? 'Good to see you. Here is what is happening in the club.'
              : "IUBAT's competitive programming club. Solve problems, learn together and make friends. Beginners are welcome."}
          </p>
          <div className="flex flex-wrap items-center gap-4">
            {me ? <Link to="/contests" className="primary">Find a contest</Link> : <Link to="/sign-in" className="primary">Join the club</Link>}
            {isStudent && <Link className="button" to="/me/registrations">My registrations</Link>}
            {!me && <Link className="button" to="/history">About us</Link>}
          </div>
        </div>
        <svg viewBox="0 0 58 58" className="hidden size-40 shrink-0 sm:block" aria-hidden="true">
          {LOGO.flatMap((row, y) => [...row].map((cell, x) => (
            <rect key={`${x}-${y}`} x={x * 12} y={y * 12} width="10" height="10" rx="2" className={cell === '#' ? 'fill-primary' : 'fill-hover'} />
          )))}
        </svg>
      </section>

      <section className="mb-8" aria-label="What you can do here">
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {EXPLORE.map(({ to, title, text, icon }) => (
            <article key={to} className={card}>
              <svg viewBox="0 0 24 24" width="28" height="28" className="mb-2" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                <path d={icon} />
              </svg>
              <h2 className="mb-1 text-base"><Link to={to} className={cardLink}>{title}</Link></h2>
              <p className={hint}>{text}</p>
            </article>
          ))}
        </div>
      </section>

      {error && <p className="error" role="alert">{error}</p>}
      {!data && !error && <p>Loading...</p>}
      {data && (
        <>
          <div className="mb-8 grid gap-8 lg:grid-cols-2">
            {events.map(({ title, all, empty, items }) => (
              <section key={title}>
                <div className={sectionHeader}>
                  <h2 className="mb-0">{title}</h2>
                  <Link to={all[0]} className="button shrink-0">{all[1]}</Link>
                </div>
                {items.length === 0 && <p className="rounded-md border border-line bg-surface p-4 text-muted">{empty}</p>}
                <div className="grid gap-4">
                  {items.map((e) => (
                    <article key={e.id} className={`${card} flex items-center gap-4`}>
                      <div className="w-14 shrink-0 rounded-md bg-primary py-2 text-center text-surface">
                        <div className="text-xl leading-tight font-bold">{e.date.getDate()}</div>
                        <div className="text-sm">{e.date.toLocaleDateString('en-GB', { month: 'short' })}</div>
                      </div>
                      <div className="min-w-0 grow">
                        <h3 className="mb-1"><Link to={e.to} className={cardLink}>{e.title}</Link></h3>
                        <p className={hint}>
                          {[e.hasTime && e.date.toLocaleTimeString('en-GB', { hour: 'numeric', minute: '2-digit', hour12: true }), e.place].filter(Boolean).join(' · ')}
                        </p>
                      </div>
                      <span className="status shrink-0">{daysUntil(e.date, now)}</span>
                    </article>
                  ))}
                </div>
              </section>
            ))}
          </div>

          <section>
            <div className={sectionHeader}>
              <h2 className="mb-0">Latest news</h2>
              <Link to="/announcements" className="button shrink-0">All announcements</Link>
            </div>
            {data.announcements.length === 0 && <p className="rounded-md border border-line bg-surface p-4 text-muted">No announcements yet.</p>}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {data.announcements.map((a) => (
                <article key={a.id} className={card}>
                  <img src={a.cover_photo || '/images/default-announcement.svg'} alt="" className="mb-4 aspect-video w-full rounded-md object-cover" />
                  <h3 className="mb-1"><Link to={`/announcements/${a.id}`} className={cardLink}>{a.title}</Link></h3>
                  <p className={hint}>{formatTime(a.created_at)}, by {a.created_by.name}</p>
                </article>
              ))}
            </div>
          </section>
        </>
      )}
    </>
  )
}
