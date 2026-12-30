import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useNavigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const PATHS = { CONTEST: 'contests', SEMINAR: 'seminars', SESSION: 'sessions' }
const KINDS = { GLOBAL_IN_APP: 'On the website, for everyone', GLOBAL_EMAIL: 'By email, to everyone with an account' }
const hint = 'mt-1 mb-0 text-sm text-muted'

async function upload(file) {
  if (!file.type.startsWith('image/')) throw new Error('The cover photo must be an image.')
  const body = new FormData()
  body.append('file', file)
  return (await api('POST', '/uploads', body)).url
}

export default function AnnouncementForm() {
  const { me } = useOutletContext()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const itemType = params.get('item_type')
  const itemId = Number(params.get('item_id'))
  const itemPath = itemType && `/${PATHS[itemType]}/${itemId}` // with an item, it is an email about that item
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const allowed =
    isManager ||
    (itemType
      ? Boolean(me?.active_scopes.some((s) => s.role === 'EXECUTIVE' && s.target_type === itemType && s.target_id === itemId))
      : Boolean(me?.has_announcement_permission))

  const [item, setItem] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [newKind, setNewKind] = useState('GLOBAL_IN_APP')
  const [asking, setAsking] = useState(false)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [sent, setSent] = useState(false)
  const description = useRef(null)
  const [mention, setMention] = useState(null) // what is being typed after an @
  const [people, setPeople] = useState([])

  useEffect(() => {
    if (!allowed || !itemPath) return
    let ignore = false
    api('GET', itemPath)
      .then((result) => { if (!ignore) setItem(result) })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [allowed, itemPath])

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

  const kind = itemType ? 'ITEM_EMAIL' : newKind
  const isEmail = kind !== 'GLOBAL_IN_APP'

  async function handleSubmit(e) {
    e.preventDefault()
    if (isEmail && !asking) return setAsking(true)
    const { title, description: text, cover } = e.currentTarget.elements
    setSending(true)
    setError('')
    try {
      const body = { kind, title: title.value.trim(), description: text.value.trim() }
      if (itemType) Object.assign(body, { item_type: itemType, item_id: itemId })
      if (cover?.files[0]) body.cover_photo = await upload(cover.files[0])
      const created = await api('POST', '/announcements', body)
      if (isEmail) setSent(true)
      else navigate(`/announcements/${created.id}`)
    } catch (err) {
      setError(err.message)
    }
    setAsking(false)
    setSending(false)
  }

  if (!me) return <Navigate to={`/sign-in?next=${encodeURIComponent(`/manage/announcements/new?${params}`)}`} replace />
  if (!allowed) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (itemType && !item) return <p>Loading...</p>

  const itemName = item?.title ?? item?.name
  let recipients = 'everyone with an account'
  if (itemType === 'SESSION') recipients = `everyone enrolled in ${itemName}, also those waiting for approval`
  else if (itemType) recipients = `everyone registered for ${itemName}${item.fee_type === 'PAID' ? ' who has paid' : ''}`
  const heading = itemType ? `Email about ${itemName}` : 'New announcement'

  if (sent) {
    return (
      <div className="max-w-[680px]">
        <title>{`${heading} | The Grid`}</title>
        <h1>{heading}</h1>
        <p role="status">The email is being sent to {recipients}. With many people this takes a few minutes.</p>
        <p className="flex flex-wrap gap-4">
          {isManager && <Link className="button" to="/manage/emails">See the emails that went out</Link>}
          {itemType ? <Link className="button" to={itemPath}>See {itemName}</Link> : <Link className="button" to="/manage">Manage</Link>}
        </p>
      </div>
    )
  }
  return (
    <div className="max-w-[680px]">
      <title>{`${heading} | The Grid`}</title>
      <h1>{heading}</h1>
      {itemType && <p>It goes to {recipients}.</p>}

      <form className="grid gap-4" onSubmit={handleSubmit}>
        <div className="grid gap-4" inert={sending || asking}>
          {!itemType && isManager && (
            <div>
              <label htmlFor="kind">Where</label>
              <select id="kind" name="kind" value={newKind} onChange={(e) => setNewKind(e.target.value)}>
                {Object.entries(KINDS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
              </select>
            </div>
          )}
          <div>
            <label htmlFor="title">{isEmail ? 'Subject' : 'Title'}</label>
            <input id="title" name="title" maxLength={200} required />
          </div>
          <div>
            <label htmlFor="description">{isEmail ? 'Message' : 'Description'}</label>
            <textarea
              id="description"
              name="description"
              ref={description}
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
            <p id="description_hint" className={hint}>
              {isEmail ? 'It is sent as plain text, so Markdown does not work here.' : 'Markdown works here.'} Type @ and a name to mention someone.
            </p>
          </div>
          {!isEmail && (
            <div>
              <label htmlFor="cover">Cover photo (optional)</label>
              <input id="cover" name="cover" type="file" accept="image/jpeg,image/png,image/gif,image/webp" />
            </div>
          )}
        </div>
        {error && <p className="error mb-0" role="alert">{error}</p>}
        {asking ? (
          <div>
            <p>Send this email to {recipients}? It can't be taken back.</p>
            <div className="flex flex-wrap gap-4">
              <button className="yes" disabled={sending}>{sending ? 'Sending...' : 'Yes, send it'}</button>
              <button type="button" disabled={sending} onClick={() => setAsking(false)}>Go back</button>
            </div>
          </div>
        ) : (
          <div>
            <button className="primary" disabled={sending}>{sending ? 'Saving...' : isEmail ? 'Send email' : 'Post announcement'}</button>
          </div>
        )}
      </form>
    </div>
  )
}
