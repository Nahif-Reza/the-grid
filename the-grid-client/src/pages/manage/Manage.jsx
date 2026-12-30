import { useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext } from 'react-router'
import { api } from '../../api'

const PATHS = { CONTEST: 'contests', SEMINAR: 'seminars', SESSION: 'sessions' }
const NAMES = { CONTEST: 'Contest', SEMINAR: 'Seminar', SESSION: 'Session' }
const PAGES = {
  CONTEST: { Edit: '', Questions: '/form', Registrations: '/registrations' },
  SEMINAR: { Edit: '', Questions: '/form', Registrations: '/registrations' },
  SESSION: { Edit: '', Members: '/members', Materials: '/materials' },
}

const CLUB = {
  Semesters: 'semesters',
  People: 'people',
  Trainers: 'trainers',
  'Items and permissions': 'scopes',
  Bans: 'bans',
  'Club pages': 'club',
  Emails: 'emails',
  'Audit log': 'audit-log',
}

export default function Manage() {
  const { me } = useOutletContext()
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')
  const scopes = me?.active_scopes

  useEffect(() => {
    if (!scopes) return
    let ignore = false
    // A scope has only its item's id.
    Promise.all(scopes.map((s) => api('GET', `/${PATHS[s.target_type]}/${s.target_id}`)))
      .then((result) => { if (!ignore) { setItems(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [scopes])

  if (!me) return <Navigate to="/sign-in?next=/manage" replace />

  const isManager = me.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR')
  const isTrainer = scopes.some((s) => s.role === 'TRAINER')
  const isExternalTrainer = me.roles.some((r) => r.trainer_type === 'EXTERNAL')
  if (!isManager && !isExternalTrainer && !me.has_announcement_permission && scopes.length === 0) {
    return <p className="error" role="alert">You don't have anything to manage.</p>
  }
  return (
    <div className="max-w-[680px]">
      <title>Manage | The Grid</title>
      <h1>Manage</h1>

      {(isManager || isTrainer || me.has_announcement_permission) && (
        <section className="mb-8">
          <h2>Create</h2>
          <p className="flex flex-wrap gap-4">
            {(isManager || me.has_announcement_permission) && <Link className="button" to="/manage/announcements/new">New announcement</Link>}
            {(isManager || isTrainer) && <Link className="button" to="/manage/contests/new">{isManager ? 'New contest' : 'New contest for your session'}</Link>}
            {isManager && <Link className="button" to="/manage/seminars/new">New seminar</Link>}
            {isManager && <Link className="button" to="/manage/sessions/new">New session</Link>}
          </p>
        </section>
      )}
      {isManager && (
        <section className="mb-8">
          <h2>Edit</h2>
          <p>
            Open one of the <Link to="/contests">contests</Link>, <Link to="/seminars">seminars</Link> or{' '}
            <Link to="/sessions">sessions</Link>. The buttons to edit it are at the top of its page.
          </p>
        </section>
      )}
      {isManager && (
        <section className="mb-8">
          <h2>The club</h2>
          <p className="flex flex-wrap gap-4">
            {Object.entries(CLUB).map(([label, path]) => <Link className="button" key={path} to={`/manage/${path}`}>{label}</Link>)}
          </p>
        </section>
      )}
      {isExternalTrainer && (
        <p>You can see the members and materials of every session. Open one of the <Link to="/sessions">sessions</Link>.</p>
      )}

      {error && <p className="error" role="alert">{error}</p>}
      {!items && !error && <p>Loading...</p>}
      {items?.length > 0 && (
        <section>
          <h2>Given to you</h2>
          {scopes.map((s, i) => (
            <article key={s.id} className="mb-4 rounded-md border border-line bg-surface p-4">
              <h3 className="mb-2">
                {items[i].title ?? items[i].name} <span className="status font-normal">{NAMES[s.target_type]}</span>
              </h3>
              <p className="mb-0 flex flex-wrap gap-4">
                {Object.entries(items[i].category === 'EXTERNAL' ? { Edit: '' } : PAGES[s.target_type]).map(([label, path]) => (
                  <Link className="button" key={label} to={`/manage/${PATHS[s.target_type]}/${s.target_id}${path}`}>{label}</Link>
                ))}
                {s.role === 'EXECUTIVE' && items[i].category !== 'EXTERNAL' && (
                  <Link className="button" to={`/manage/announcements/new?item_type=${s.target_type}&item_id=${s.target_id}`}>Email</Link>
                )}
              </p>
            </article>
          ))}
        </section>
      )}
    </div>
  )
}
