import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useNavigate, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const CATEGORIES = { INTERNAL: 'Internal', EXTERNAL: 'External' }
const TYPES = {
  WEEKLY: 'Weekly',
  MONTHLY: 'Monthly',
  BATTLE_OF_INTELLECTS: 'Battle of Intellects',
  SELECTION: 'Selection',
  SESSION_SPECIFIC: 'Session specific',
  LONG: 'Long',
}
const JUDGES = { CODEFORCES: 'Codeforces', VJUDGE: 'Vjudge' }
const FEES = { FREE: 'Free', PAID: 'Paid' }
const METHODS = { ONLINE: 'Online', OFFLINE: 'In person', HYBRID: 'Online or in person' }
const TIMES = ['start_time', 'end_time', 'registration_deadline', 'payment_deadline']
const TEXTS = [
  'title', 'description', 'judge', 'link', 'password', 'amount', 'offline_payment_date', 'offline_payment_place',
  'host_university', 'contest_date', 'standings_link', 'problemset_link', 'editorial_link',
]
const half = 'grid gap-4 sm:grid-cols-2'
const hint = 'mt-1 mb-0 text-sm text-muted'

// An <input type="datetime-local"> takes the local time, as 2027-01-05T15:00
function toInputTime(value) {
  if (!value) return ''
  const date = new Date(value)
  return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}

// The contest as the text that the inputs hold
function toForm(contest) {
  return Object.fromEntries([
    ...TEXTS.map((name) => [name, contest?.[name] ?? '']),
    ...TIMES.map((name) => [name, toInputTime(contest?.[name])]),
  ])
}

function toValue(name, text) {
  if (text === '') return null
  return TIMES.includes(name) ? new Date(text).toISOString() : text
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

export default function ContestForm() {
  const { me } = useOutletContext()
  const { id } = useParams() // none for a new contest
  const navigate = useNavigate()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const trainerSessions = (me?.active_scopes ?? [])
    .filter((s) => s.role === 'TRAINER' && s.target_type === 'SESSION')
    .map((s) => s.target_id)
  const allowed = isManager || (id ? me?.active_scopes.some((s) => s.role === 'EXECUTIVE' && s.target_type === 'CONTEST' && s.target_id === Number(id)) : trainerSessions.length > 0)

  const [contest, setContest] = useState(null)
  const [sessions, setSessions] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [newCategory, setNewCategory] = useState('INTERNAL')
  const [newType, setNewType] = useState(isManager ? 'WEEKLY' : 'SESSION_SPECIFIC') // a Trainer can only create these
  const [newFee, setNewFee] = useState('FREE')
  const [newMethod, setNewMethod] = useState('ONLINE')
  const [links, setLinks] = useState([{ label: '', url: '' }])
  const [sending, setSending] = useState(false)
  const [saves, setSaves] = useState(0) // changing it fills the inputs again from the server's answer
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const description = useRef(null)
  const [mention, setMention] = useState(null) // what is being typed after an @
  const [people, setPeople] = useState([])

  useEffect(() => {
    if (!allowed) return
    let ignore = false
    api('GET', id ? `/contests/${id}` : '/sessions?size=100')
      .then((result) => {
        if (ignore) return
        if (id) {
          setContest(result)
          setLinks(result.links ?? [])
        } else setSessions(result.items)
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
      const body = Object.fromEntries(Object.entries(values).map(([name, text]) => [name, toValue(name, text)]))
      const created = await api('POST', '/contests', {
        ...body,
        category: newCategory,
        cover_photo: cover ?? null,
        ...(newCategory === 'INTERNAL'
          ? { internal_type: newType, registration_form: { fields: [] } }
          : { links }),
      })
      navigate(newCategory === 'INTERNAL' ? `/manage/contests/${created.id}/form` : `/contests/${created.id}`)
      return ''
    }

    // Only what changed is sent: every update notifies the registered Students.
    const before = toForm(contest)
    const changes = {}
    for (const [name, text] of Object.entries(values)) {
      if (text !== before[name]) changes[name] = toValue(name, text)
    }
    if (cover !== undefined) changes.cover_photo = cover
    if (contest.category === 'EXTERNAL' && JSON.stringify(links) !== JSON.stringify(contest.links)) changes.links = links
    if (Object.keys(changes).length === 0) return 'Nothing changed.'
    const updated = await api('PATCH', `/contests/${id}`, changes)
    setContest(updated)
    setLinks(updated.links ?? [])
    setSaves((n) => n + 1)
    return 'Saved.'
  }

  async function publish() {
    setContest(await api('POST', `/contests/${id}/publish`))
    return 'Published.'
  }

  async function extend(form) {
    const payment_deadline = new Date(form.elements.new_deadline.value).toISOString()
    setContest(await api('POST', `/contests/${id}/payment-deadline`, { payment_deadline }))
    return 'The payment deadline was extended.'
  }

  if (!me) return <Navigate to={`/sign-in?next=/manage/contests/${id ?? 'new'}`} replace />
  if (!allowed) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (id ? !contest : !sessions) return <p>Loading...</p>

  const initial = toForm(contest)
  const category = contest?.category ?? newCategory
  const internal = category === 'INTERNAL'
  const type = contest?.internal_type ?? newType
  const fee = contest?.fee_type ?? newFee
  const method = contest?.payment_method ?? newMethod
  const setLink = (index, change) => setLinks(links.map((link, i) => (i === index ? { ...link, ...change } : link)))

  return (
    <div className="max-w-[680px]">
      <title>{`${id ? 'Edit contest' : 'New contest'} | The Grid`}</title>
      <h1>{id ? `Edit ${contest.title}` : 'New contest'}</h1>
      {id && (
        <p className="flex flex-wrap items-center gap-4">
          <span className="status">{internal ? TYPES[type] : 'External'}</span>
          {contest.is_published === false && <span className="status">Draft</span>}
          <Link className="button" to={`/contests/${id}`}>See the contest</Link>
          {internal && <Link className="button" to={`/manage/contests/${id}/form`}>Questions</Link>}
          {internal && <Link className="button" to={`/manage/contests/${id}/registrations`}>Registrations</Link>}
        </p>
      )}
      {!id && !isManager && <p>A contest for your session. The Manager or an Advisor publishes it.</p>}

      <form className="grid gap-4" onSubmit={(e) => { e.preventDefault(); const form = e.currentTarget; run(() => save(form)) }} onChange={() => setMessage('')}>
        <div key={saves} className="grid gap-4" inert={sending}>
          {!id && isManager && (
            <div className={half}>
          <div>
            <label htmlFor="category">Category</label>
            <select id="category" name="category" value={newCategory} onChange={(e) => setNewCategory(e.target.value)}>
              {Object.entries(CATEGORIES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
            </select>
          </div>
          {internal && (
            <div>
            <label htmlFor="internal_type">Type</label>
            <select id="internal_type" name="internal_type" value={newType} onChange={(e) => setNewType(e.target.value)}>
              {Object.entries(TYPES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
            </select>
          </div>
          )}
            </div>
          )}
          {!id && internal && type === 'SESSION_SPECIFIC' && (
            <div>
              <label htmlFor="session_id">Session</label>
              <select id="session_id" name="session_id" defaultValue="" required>
                <option value="" disabled>Choose</option>
                {sessions
                  .filter((s) => isManager || trainerSessions.includes(s.id))
                  .map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </div>
          )}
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
          {internal ? (
            <>
              <div className={half}>
                <div>
                  <label htmlFor="judge">Judge</label>
                  <select id="judge" name="judge" defaultValue={initial.judge || 'CODEFORCES'}>
                    {Object.entries(JUDGES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
                  </select>
                </div>
                <div>
            <label htmlFor="link">Contest link</label>
            <input id="link" name="link" defaultValue={initial.link} type="url" placeholder="https://" required />
          </div>
              </div>
              <div>
                <label htmlFor="password">Contest password (optional)</label>
                <input id="password" name="password" defaultValue={initial.password} maxLength={100} autoComplete="off" aria-describedby="password_hint" />
                <p id="password_hint" className={hint}>Only staff can see it here.</p>
              </div>
              <div className={half}>
                <div>
            <label htmlFor="start_time">Starts</label>
            <input id="start_time" name="start_time" defaultValue={initial.start_time} type="datetime-local" required />
          </div>
                <div>
            <label htmlFor="end_time">Ends</label>
            <input id="end_time" name="end_time" defaultValue={initial.end_time} type="datetime-local" required />
          </div>
                <div>
            <label htmlFor="registration_deadline">Register before</label>
            <input id="registration_deadline" name="registration_deadline" defaultValue={initial.registration_deadline} type="datetime-local" required />
          </div>
              </div>
              {!id && (
                <div className={half}>
                <div>
            <label htmlFor="fee_type">Fee</label>
            <select id="fee_type" name="fee_type" value={newFee} onChange={(e) => setNewFee(e.target.value)}>
              {Object.entries(FEES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
            </select>
          </div>
                {fee === 'PAID' && (
                  <div>
            <label htmlFor="payment_method">Payment</label>
            <select id="payment_method" name="payment_method" value={newMethod} onChange={(e) => setNewMethod(e.target.value)}>
              {Object.entries(METHODS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
            </select>
          </div>
                )}
                </div>
              )}
              {fee === 'PAID' && (
                <div className={half}>
                  <div>
            <label htmlFor="amount">Amount (BDT)</label>
            <input id="amount" name="amount" defaultValue={initial.amount} type="number" min="1" step="0.01" required />
          </div>
                  {method !== 'ONLINE' && (
                    <>
                      <div>
            <label htmlFor="offline_payment_date">Day to pay in person</label>
            <input id="offline_payment_date" name="offline_payment_date" defaultValue={initial.offline_payment_date} type="date" required />
          </div>
                      <div>
            <label htmlFor="offline_payment_place">Place to pay in person</label>
            <input id="offline_payment_place" name="offline_payment_place" defaultValue={initial.offline_payment_place} maxLength={200} required />
          </div>
                      {!id && (
                        <div>
            <label htmlFor="payment_deadline">Pay in person before</label>
            <input id="payment_deadline" name="payment_deadline" defaultValue={initial.payment_deadline} type="datetime-local" required />
          </div>
                      )}
                    </>
                  )}
                </div>
              )}
            </>
          ) : (
            <>
              <div className={half}>
                <div>
            <label htmlFor="host_university">Host university</label>
            <input id="host_university" name="host_university" defaultValue={initial.host_university} maxLength={200} required />
          </div>
                <div>
            <label htmlFor="contest_date">Date</label>
            <input id="contest_date" name="contest_date" defaultValue={initial.contest_date} type="date" required />
          </div>
              </div>
              <fieldset className="grid gap-2">
                <legend className="mb-1 font-semibold">Links</legend>
                <p className="mb-0 text-sm text-muted">At least one, such as the organizer's website.</p>
                {links.map((link, i) => (
                  <div key={i} className="flex flex-wrap gap-2 sm:flex-nowrap">
                    <input aria-label={`Name of link ${i + 1}`} placeholder="Website" value={link.label} maxLength={100} required onChange={(e) => setLink(i, { label: e.target.value })} />
                    <input aria-label={`Address of link ${i + 1}`} placeholder="https://" type="url" value={link.url} required onChange={(e) => setLink(i, { url: e.target.value })} />
                    <button type="button" disabled={links.length === 1} onClick={() => setLinks(links.filter((_, j) => j !== i))}>Remove</button>
                  </div>
                ))}
                <div>
                  <button type="button" onClick={() => setLinks([...links, { label: '', url: '' }])}>Add a link</button>
                </div>
              </fieldset>
              {id && (
                <>
                  <div>
            <label htmlFor="standings_link">Standings link (optional)</label>
            <input id="standings_link" name="standings_link" defaultValue={initial.standings_link} type="url" />
          </div>
                  <div>
            <label htmlFor="problemset_link">Problem set link (optional)</label>
            <input id="problemset_link" name="problemset_link" defaultValue={initial.problemset_link} type="url" />
          </div>
                  <div>
            <label htmlFor="editorial_link">Editorial link (optional)</label>
            <input id="editorial_link" name="editorial_link" defaultValue={initial.editorial_link} type="url" />
          </div>
                </>
              )}
            </>
          )}
          <div>
            <label htmlFor="cover">{contest?.cover_photo ? 'New cover photo' : 'Cover photo'} (optional)</label>
            <input id="cover" name="cover" type="file" accept="image/jpeg,image/png,image/gif,image/webp" />
            {contest?.cover_photo && (
              <div className="mt-2 flex flex-wrap items-center gap-4">
                <img src={contest.cover_photo} alt="The cover now" className="h-20 rounded-md object-cover" />
                <label className="mb-0 flex items-center gap-2">
                  <input name="remove_cover" type="checkbox" /> Remove it
                </label>
              </div>
            )}
          </div>
        </div>
        {contest?.is_published && <p className="mb-0 text-muted">Registered Students get a notification when you save.</p>}
        {error && <p className="error mb-0" role="alert">{error}</p>}
        <div className="flex flex-wrap items-center gap-4">
          <button className="primary" disabled={sending}>{sending ? 'Saving...' : id ? 'Save changes' : 'Create contest'}</button>
          <span role="status">{message}</span>
        </div>
      </form>

      {id && contest.payment_deadline && (
        <section className="mt-8">
          <h2>Payment deadline</h2>
          <p>Payments in person are taken until {new Date(contest.payment_deadline).toLocaleString('en-GB', { dateStyle: 'medium', timeStyle: 'short', hour12: true })}.</p>
          <form className="flex flex-wrap items-end gap-4" onSubmit={(e) => { e.preventDefault(); const form = e.currentTarget; run(() => extend(form)) }}>
            <div>
              <label htmlFor="new_deadline">Extend it to</label>
              <input id="new_deadline" name="new_deadline" type="datetime-local" min={initial.payment_deadline} required />
            </div>
            <button disabled={sending}>Extend</button>
          </form>
        </section>
      )}
      {id && contest.is_published === false && (
        <section className="mt-8">
          <h2>Publish</h2>
          {asking ? (
            <div>
              <p>{contest.session_id ? "The session's members" : 'Everyone'} will see the contest and Students can register. Its questions can't be changed after that. Changes you haven't saved are not included.</p>
              <div className="flex flex-wrap gap-4">
                <button type="button" className="yes" disabled={sending} onClick={() => run(publish)}>Yes, publish it</button>
                <button type="button" disabled={sending} onClick={() => setAsking(false)}>Go back</button>
              </div>
            </div>
          ) : (
            <button type="button" disabled={sending} onClick={() => setAsking(true)}>Publish the contest</button>
          )}
        </section>
      )}
    </div>
  )
}
