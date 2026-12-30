import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useNavigate, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const LEVELS = { BEGINNER: 'Beginner', INTERMEDIATE: 'Intermediate', ADVANCED: 'Advanced' }
const DAYS = {
  SUNDAY: 'Sunday',
  MONDAY: 'Monday',
  TUESDAY: 'Tuesday',
  WEDNESDAY: 'Wednesday',
  THURSDAY: 'Thursday',
  FRIDAY: 'Friday',
  SATURDAY: 'Saturday',
}
const hint = 'mt-1 mb-0 text-sm text-muted'

// The session as the text that the inputs hold
function toForm(session) {
  return {
    name: session?.name ?? '',
    type: session?.type ?? 'BEGINNER',
    description: session?.description ?? '',
    syllabus: session?.syllabus ?? '',
    day_of_week: session?.day_of_week ?? 'SUNDAY',
    time: session?.time.slice(0, 5) ?? '',
    room: session?.room ?? '',
  }
}

function readForm(form) {
  const values = {}
  for (const [name, value] of new FormData(form)) {
    if (typeof value === 'string' && name !== 'remove_cover') values[name] = value.trim()
  }
  return values
}

async function upload(file) {
  const body = new FormData()
  body.append('file', file)
  return (await api('POST', '/uploads', body)).url
}

// The new cover photo, null to remove it, or undefined to leave it as it is
async function getCover({ cover, remove_cover }) {
  const file = cover.files[0]
  if (!file) return remove_cover?.checked ? null : undefined
  if (!file.type.startsWith('image/')) throw new Error('The cover photo must be an image.')
  return upload(file)
}

export default function SessionForm() {
  const { me } = useOutletContext()
  const { id } = useParams() // none for a new session
  const navigate = useNavigate()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const allowed = isManager || Boolean(id && me?.active_scopes.some((s) => s.target_type === 'SESSION' && s.target_id === Number(id)))

  const [session, setSession] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [sending, setSending] = useState(false)
  const [saves, setSaves] = useState(0) // changing it fills the inputs again from the server's answer
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const description = useRef(null)
  const [mention, setMention] = useState(null) // what is being typed after an @
  const [people, setPeople] = useState([])

  useEffect(() => {
    if (!allowed || !id) return
    let ignore = false
    api('GET', `/sessions/${id}`)
      .then((result) => { if (!ignore) setSession(result) })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [id, allowed])

  useEffect(() => {
    if (!mention) return
    let ignore = false
    const timer = setTimeout(() => {
      api('GET', `/mentions/search?q=${encodeURIComponent(mention.q)}`)
        .then((result) => { if (!ignore) setPeople(result) })
        .catch(() => {}) // the mention can still be left as plain text
    }, 250)
    return () => {
      ignore = true
      clearTimeout(timer)
    }
  }, [mention])

  function handleDescription(e) {
    const { value, selectionStart: end } = e.target
    const q = value.slice(0, end).match(/(?:^|\s)@([^\s@[\]]+(?: [^\s@[\]]+)?)$/)?.[1]
    if (!q || q.length < 2) setPeople([])
    setMention(q?.length >= 2 ? { q, start: end - q.length - 1, end } : null)
  }

  function insertMention({ id: userId, name }) {
    const text = `@[${name.replace(/[[\]]/g, '')}](${userId}) `
    description.current.setRangeText(text, mention.start, mention.end, 'end')
    description.current.focus()
    setMention(null)
    setPeople([])
  }

  async function run(action) {
    setSending(true)
    setError('')
    setMessage('')
    try {
      setMessage(await action())
    } catch (e) {
      setError(e.message)
    }
    setAsking(false)
    setSending(false)
  }

  async function save(form) {
    const values = readForm(form)
    const cover = await getCover(form.elements)
    if (!id) {
      const created = await api('POST', '/sessions', { ...values, cover_photo: cover ?? null })
      navigate(`/sessions/${created.id}`)
      return ''
    }

    // Only what changed is sent: every update notifies the enrolled Students.
    const before = toForm(session)
    const changes = Object.fromEntries(Object.entries(values).filter(([name, text]) => text !== before[name]))
    if (cover !== undefined) changes.cover_photo = cover
    if (Object.keys(changes).length === 0) return 'Nothing changed.'
    setSession(await api('PATCH', `/sessions/${id}`, changes))
    setSaves((n) => n + 1)
    return 'Saved.'
  }

  async function close() {
    setSession(await api('POST', `/sessions/${id}/close`))
    return 'The session was ended.'
  }

  if (!me) return <Navigate to={`/sign-in?next=/manage/sessions/${id ?? 'new'}`} replace />
  if (!allowed) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (id && !session) return <p>Loading...</p>

  const initial = toForm(session)
  return (
    <div className="max-w-[680px]">
      <title>{`${id ? 'Edit session' : 'New session'} | The Grid`}</title>
      <h1>{id ? `Edit ${session.name}` : 'New session'}</h1>
      {id ? (
        <p className="flex flex-wrap items-center gap-4">
          {session.status === 'CLOSED' && <span className="status">Closed</span>}
          <Link className="button" to={`/sessions/${id}`}>See the session</Link>
          <Link className="button" to={`/manage/sessions/${id}/members`}>Members</Link>
          <Link className="button" to={`/manage/sessions/${id}/materials`}>Materials</Link>
        </p>
      ) : (
        <p>The session is added to the current semester, and Students can enroll right away.</p>
      )}

      <form className="grid gap-4" onSubmit={(e) => { e.preventDefault(); const form = e.currentTarget; run(() => save(form)) }} onChange={() => setMessage('')}>
        <div key={saves} className="grid gap-4" inert={sending}>
          <div>
            <label htmlFor="name">Name</label>
            <input id="name" name="name" defaultValue={initial.name} maxLength={200} required />
          </div>
          <div>
            <label htmlFor="type">Level</label>
            <select id="type" name="type" defaultValue={initial.type} aria-describedby="type_hint">
              {Object.entries(LEVELS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
            </select>
            <p id="type_hint" className={hint}>Beginner enrollments are confirmed at once. The others need approval.</p>
          </div>
          <div>
            <label htmlFor="description">Description</label>
            <textarea
              id="description"
              name="description"
              ref={description}
              defaultValue={initial.description}
              onChange={handleDescription}
              aria-describedby="description_hint"
              required
            />
            {mention && people.length > 0 && (
              <div className="mt-1 flex flex-wrap gap-2" role="group" aria-label="People to mention">
                {people.map((p) => (
                  <button key={p.id} type="button" onClick={() => insertMention(p)}>
                    {p.name}{p.student_id && ` (${p.student_id})`}
                  </button>
                ))}
              </div>
            )}
            <p id="description_hint" className={hint}>Markdown works here. Type @ and a name to mention someone.</p>
          </div>
          <div>
            <label htmlFor="syllabus">Syllabus</label>
            <textarea id="syllabus" name="syllabus" defaultValue={initial.syllabus} aria-describedby="syllabus_hint" required />
            <p id="syllabus_hint" className={hint}>Markdown works here too.</p>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="day_of_week">Day</label>
              <select id="day_of_week" name="day_of_week" defaultValue={initial.day_of_week}>
                {Object.entries(DAYS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
              </select>
            </div>
            <div>
            <label htmlFor="time">Time</label>
            <input id="time" name="time" defaultValue={initial.time} type="time" required />
          </div>
            <div>
            <label htmlFor="room">Room</label>
            <input id="room" name="room" defaultValue={initial.room} maxLength={50} required />
          </div>
          </div>
          <div>
            <label htmlFor="cover">{session?.cover_photo ? 'New cover photo' : 'Cover photo'} (optional)</label>
            <input id="cover" name="cover" type="file" accept="image/jpeg,image/png,image/gif,image/webp" />
            {session?.cover_photo && (
              <div className="mt-2 flex flex-wrap items-center gap-4">
                <img src={session.cover_photo} alt="The cover now" className="h-20 rounded-md object-cover" />
                <label className="mb-0 flex items-center gap-2">
                  <input name="remove_cover" type="checkbox" /> Remove it
                </label>
              </div>
            )}
          </div>
        </div>
        {id && <p className="mb-0 text-muted">Enrolled Students get a notification when you save.</p>}
        {error && <p className="error mb-0" role="alert">{error}</p>}
        <div className="flex flex-wrap items-center gap-4">
          <button className="primary" disabled={sending}>{sending ? 'Saving...' : id ? 'Save changes' : 'Create session'}</button>
          <span role="status">{message}</span>
        </div>
      </form>

      {id && isManager && session.status === 'ACTIVE' && (
        <section className="mt-8">
          <h2>End the session early</h2>
          {asking ? (
            <div>
              <p>Nobody can enroll after this, and the enrolled Students are told. This can't be undone.</p>
              <div className="flex flex-wrap gap-4">
                <button type="button" className="no" disabled={sending} onClick={() => run(close)}>Yes, end the session</button>
                <button type="button" disabled={sending} onClick={() => setAsking(false)}>Go back</button>
              </div>
            </div>
          ) : (
            <button type="button" disabled={sending} onClick={() => setAsking(true)}>End the session</button>
          )}
        </section>
      )}
    </div>
  )
}
