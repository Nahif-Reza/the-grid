import { useEffect, useState } from 'react'
import { Link, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const LEVELS = { BEGINNER: 'Beginner', INTERMEDIATE: 'Intermediate', ADVANCED: 'Advanced' }
const card = 'rounded-md border border-line bg-surface p-4'
const hint = 'mb-0 text-sm text-muted'
const grid = 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'

function formatWeekly(day, time) {
  const clock = new Date(`2000-01-01T${time}`).toLocaleTimeString('en-GB', { hour: 'numeric', minute: '2-digit', hour12: true })
  return `${day[0]}${day.slice(1).toLowerCase()}s, ${clock}`
}

export default function Sessions() {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const [params, setParams] = useSearchParams()
  const chosen = signedIn ? (params.get('semester') ?? '') : '' // a Visitor can't see the list of semesters
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    Promise.all([
      // shortcut: shows 100 sessions at most, add pages when a semester has more
      api('GET', `/sessions?size=100${chosen && `&semester_id=${encodeURIComponent(chosen)}`}`),
      api('GET', '/semesters/current').catch((e) => {
        if (e.status === 404) return null // no semester has been started
        throw e
      }),
      signedIn ? api('GET', '/semesters?size=100') : { items: [] },
    ])
      .then(([sessions, current, semesters]) => {
        if (ignore) return
        setData({ sessions: sessions.items, current, semesters: semesters.items })
        setError('')
      })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [chosen, signedIn])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  const { sessions, current, semesters } = data
  return (
    <>
      <title>Sessions | The Grid</title>
      <h1>Sessions</h1>
      {semesters.length > 0 ? (
        <div className="mb-8 max-w-[300px]">
          <label htmlFor="semester">Semester</label>
          <select id="semester" value={chosen || current?.id} onChange={(e) => setParams({ semester: e.target.value })}>
            {semesters.map((s) => <option key={s.id} value={s.id}>{s.name}{s.is_current && ' (current)'}</option>)}
          </select>
        </div>
      ) : (
        current && <p>{current.name}</p>
      )}

      {sessions.length === 0 && <p>No sessions this semester yet.</p>}
      {Object.entries(LEVELS).map(([type, label]) => {
        const items = sessions.filter((s) => s.type === type)
        if (items.length === 0) return null
        return (
          <section key={type} className="mb-8">
            <h2>{label}</h2>
            <div className={grid}>
              {items.map((s) => (
                <article key={s.id} className={card}>
                  <img src={s.cover_photo || '/images/default-session.svg'} alt="" className="mb-4 aspect-video w-full rounded-md object-cover" />
                  <h3 className="mb-1"><Link to={`/sessions/${s.id}`}>{s.name}</Link></h3>
                  <p className={hint}>{formatWeekly(s.day_of_week, s.time)}</p>
                  <p className={hint}>Room {s.room}</p>
                  {s.trainers.length > 0 && <p className={hint}>Trainers: {s.trainers.map((t) => t.name).join(', ')}</p>}
                  {s.status === 'CLOSED' && <p className="mt-2 mb-0"><span className="status">Closed</span></p>}
                </article>
              ))}
            </div>
          </section>
        )
      })}
    </>
  )
}
