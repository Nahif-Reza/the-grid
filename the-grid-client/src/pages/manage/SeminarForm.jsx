import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useNavigate, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const hint = 'mt-1 mb-0 text-sm text-muted'

// An <input type="datetime-local"> takes the local time, as 2027-01-05T15:00
function toInputTime(value) {
  if (!value) return ''
  const date = new Date(value)
  return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}

// The seminar as the text that the inputs hold
function toForm(seminar) {
  return {
    title: seminar?.title ?? '',
    description: seminar?.description ?? '',
    speaker: seminar?.speaker ?? '',
    room: seminar?.room ?? '',
    start_time: toInputTime(seminar?.start_time),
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

export default function SeminarForm() {
  const { me } = useOutletContext()
  const { id } = useParams() // none for a new seminar
  const navigate = useNavigate()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const allowed = isManager || Boolean(id && me?.active_scopes.some((s) => s.role === 'EXECUTIVE' && s.target_type === 'SEMINAR' && s.target_id === Number(id)))

  const [seminar, setSeminar] = useState(null)
  const [published, setPublished] = useState(false)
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
    Promise.all([api('GET', `/seminars/${id}`), api('GET', `/seminars/${id}/form`)])
      .then(([result, form]) => {
        if (ignore) return
        setSeminar(result)
        setPublished(form.is_published)
      })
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
      const created = await api('POST', '/seminars', {
        ...values,
        start_time: new Date(values.start_time).toISOString(),
        cover_photo: cover ?? null,
        registration_form: { fields: [] },
      })
      navigate(`/manage/seminars/${created.id}/form`)
      return ''
    }

    // Only what changed is sent: every update notifies the registered Students.
    const before = toForm(seminar)
    const changes = Object.fromEntries(Object.entries(values).filter(([name, text]) => text !== before[name]))
    if (changes.start_time) changes.start_time = new Date(changes.start_time).toISOString()
    if (cover !== undefined) changes.cover_photo = cover
    if (Object.keys(changes).length === 0) return 'Nothing changed.'
    setSeminar(await api('PATCH', `/seminars/${id}`, changes))
    setSaves((n) => n + 1)
    return 'Saved.'
  }

  async function publish() {
    await api('POST', `/seminars/${id}/publish`)
    setPublished(true)
    return 'Registration is open.'
  }

  if (!me) return <Navigate to={`/sign-in?next=/manage/seminars/${id ?? 'new'}`} replace />
  if (!allowed) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (id && !seminar) return <p>Loading...</p>

  const initial = toForm(seminar)
  return (
    <div className="max-w-[680px]">
      <title>{`${id ? 'Edit seminar' : 'New seminar'} | The Grid`}</title>
      <h1>{id ? `Edit ${seminar.title}` : 'New seminar'}</h1>
      {id ? (
        <p className="flex flex-wrap items-center gap-4">
          {!published && <span className="status">Registration not open</span>}
          <Link className="button" to={`/seminars/${id}`}>See the seminar</Link>
          <Link className="button" to={`/manage/seminars/${id}/form`}>Questions</Link>
          <Link className="button" to={`/manage/seminars/${id}/registrations`}>Registrations</Link>
        </p>
      ) : (
        <p>Everyone can see the seminar as soon as you create it. Registration opens when you publish it.</p>
      )}

      <form className="grid gap-4" onSubmit={(e) => { e.preventDefault(); const form = e.currentTarget; run(() => save(form)) }} onChange={() => setMessage('')}>
        <div key={saves} className="grid gap-4" inert={sending}>
          <div>
            <label htmlFor="title">Title</label>
            <input id="title" name="title" defaultValue={initial.title} maxLength={200} required />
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
            <label htmlFor="speaker">Speaker</label>
            <textarea id="speaker" name="speaker" className="min-h-20" defaultValue={initial.speaker} maxLength={2000} required />
          </div>
          <div>
            <label htmlFor="start_time">Starts</label>
            <input id="start_time" name="start_time" defaultValue={initial.start_time} type="datetime-local" required />
          </div>
          <div>
            <label htmlFor="room">Room</label>
            <input id="room" name="room" defaultValue={initial.room} maxLength={50} required />
          </div>
          <div>
            <label htmlFor="cover">{seminar?.cover_photo ? 'New cover photo' : 'Cover photo'} (optional)</label>
            <input id="cover" name="cover" type="file" accept="image/jpeg,image/png,image/gif,image/webp" />
            {seminar?.cover_photo && (
              <div className="mt-2 flex flex-wrap items-center gap-4">
                <img src={seminar.cover_photo} alt="The cover now" className="h-20 rounded-md object-cover" />
                <label className="mb-0 flex items-center gap-2">
                  <input name="remove_cover" type="checkbox" /> Remove it
                </label>
              </div>
            )}
          </div>
        </div>
        {published && <p className="mb-0 text-muted">Registered Students get a notification when you save.</p>}
        {error && <p className="error mb-0" role="alert">{error}</p>}
        <div className="flex flex-wrap items-center gap-4">
          <button className="primary" disabled={sending}>{sending ? 'Saving...' : id ? 'Save changes' : 'Create seminar'}</button>
          <span role="status">{message}</span>
        </div>
      </form>

      {id && !published && (
        <section className="mt-8">
          <h2>Open registration</h2>
          {asking ? (
            <div>
              <p>Students can register after this, and the questions can't be changed any more.</p>
              <div className="flex flex-wrap gap-4">
                <button type="button" className="yes" disabled={sending} onClick={() => run(publish)}>Yes, publish it</button>
                <button type="button" disabled={sending} onClick={() => setAsking(false)}>Go back</button>
              </div>
            </div>
          ) : (
            <button type="button" disabled={sending} onClick={() => setAsking(true)}>Publish the seminar</button>
          )}
        </section>
      )}
    </div>
  )
}
