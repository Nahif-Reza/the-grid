import { useEffect, useRef, useState } from 'react'
import Markdown from 'react-markdown'
import { Link, Navigate, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const KINDS = { DOCUMENT: 'Document', CODE_SNIPPET: 'Code', PROBLEM_LINK: 'Problem', OTHER: 'Other' }
const NEW = { id: null, title: '', content: '', description: '' }
const hint = 'mt-1 mb-0 text-sm text-muted'

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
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

export default function SessionMaterials() {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const { id } = useParams()
  const [session, setSession] = useState(null)
  const [materials, setMaterials] = useState([])
  const [loadError, setLoadError] = useState('')
  const [editing, setEditing] = useState(null) // NEW, a material, or null when the form is closed
  const [kind, setKind] = useState('DOCUMENT')
  const [asking, setAsking] = useState(null) // the material whose deleting is being confirmed
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const description = useRef(null)
  const [mention, setMention] = useState(null) // what is being typed after an @
  const [people, setPeople] = useState([])

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    Promise.all([api('GET', `/sessions/${id}`), api('GET', `/sessions/${id}/materials`)])
      .then(([result, list]) => {
        if (ignore) return
        setSession(result)
        setMaterials(list)
      })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [id, signedIn])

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

  function openForm(material) {
    setEditing(material)
    setKind(material.kind ?? 'DOCUMENT')
    setError('')
    setMention(null)
    setPeople([])
  }

  async function handleSubmit(e) {
    e.preventDefault()
    const { elements } = e.currentTarget
    setSending(true)
    setError('')
    try {
      const file = elements.file?.files[0]
      const body = {
        title: elements.title.value.trim(),
        description: elements.description.value.trim(),
        content: elements.content.value.trim(),
      }
      if (!file && !body.content) throw new Error('Write a link or some text, or choose a file.')
      if (file) body.content = await upload(file)
      const cover = await getCover(elements)
      if (cover !== undefined) body.cover_photo = cover
      if (editing.id) {
        const updated = await api('PATCH', `/materials/${editing.id}`, body)
        setMaterials(materials.map((m) => (m.id === updated.id ? updated : m)))
      } else {
        const created = await api('POST', `/sessions/${id}/materials`, { ...body, kind })
        setMaterials([created, ...materials])
      }
      setEditing(null)
    } catch (err) {
      setError(err.message)
    }
    setSending(false)
  }

  async function handleDelete(materialId) {
    setSending(true)
    setError('')
    try {
      await api('DELETE', `/materials/${materialId}`)
      setMaterials(materials.filter((m) => m.id !== materialId))
    } catch (e) {
      setError(e.message)
    }
    setAsking(null)
    setSending(false)
  }

  if (!me) return <Navigate to={`/sign-in?next=/manage/sessions/${id}/materials`} replace />
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (!session) return <p>Loading...</p>

  const isManager = me.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR')
  const canAdd = isManager || me.active_scopes.some((s) => s.target_type === 'SESSION' && s.target_id === Number(id))
  const takesFile = kind === 'DOCUMENT' || kind === 'OTHER'
  return (
    <div className="max-w-[680px]">
      <title>{`Materials of ${session.name} | The Grid`}</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <h1 className="mb-0">Materials of {session.name}</h1>
        {canAdd && !editing && <button type="button" className="primary" onClick={() => openForm(NEW)}>Add material</button>}
      </header>
      <p><Link className="button" to={`/sessions/${id}`}>See {session.name}</Link></p>

      {editing && (
        <form key={editing.id} className="mb-8 grid gap-4" onSubmit={handleSubmit}>
          <h2 className="mb-0">{editing.id ? `Edit ${editing.title}` : 'New material'}</h2>
          {!editing.id && (
            <div>
          <label htmlFor="kind">Kind</label>
          <select id="kind" name="kind" value={kind} onChange={(e) => setKind(e.target.value)}>
            {Object.entries(KINDS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
          </select>
        </div>
          )}
          <div>
          <label htmlFor="title">Title</label>
          <input id="title" name="title" defaultValue={editing.title} maxLength={200} required />
        </div>
          <div>
            <label htmlFor="content">{{ DOCUMENT: 'Link or text', CODE_SNIPPET: 'Code', PROBLEM_LINK: 'Problem link', OTHER: 'Link or text' }[kind]}</label>
            {kind === 'CODE_SNIPPET' ? (
              <textarea id="content" name="content" className="font-mono" defaultValue={editing.content} spellCheck={false} required />
            ) : (
              <input id="content" name="content" type={kind === 'PROBLEM_LINK' ? 'url' : 'text'} defaultValue={editing.content} placeholder="https://" required={kind === 'PROBLEM_LINK'} />
            )}
          </div>
          {takesFile && (
            <div>
              <label htmlFor="file">Or choose a file (optional)</label>
              <input id="file" name="file" type="file" accept="application/pdf,image/jpeg,image/png,image/gif,image/webp" />
              <p className={hint}>A PDF or an image. Its link replaces the one above.</p>
            </div>
          )}
          <div>
          <label htmlFor="description">Description</label>
          <textarea
            id="description"
            name="description"
            ref={description}
            defaultValue={editing.description}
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
          <label htmlFor="cover">{editing?.cover_photo ? 'New cover photo' : 'Cover photo'} (optional)</label>
          <input id="cover" name="cover" type="file" accept="image/jpeg,image/png,image/gif,image/webp" />
          {editing?.cover_photo && (
            <div className="mt-2 flex flex-wrap items-center gap-4">
              <img src={editing.cover_photo} alt="The cover now" className="h-20 rounded-md object-cover" />
              <label className="mb-0 flex items-center gap-2">
                <input name="remove_cover" type="checkbox" /> Remove it
              </label>
            </div>
          )}
        </div>
          {error && <p className="error mb-0" role="alert">{error}</p>}
          <div className="flex gap-4">
            <button className="primary" disabled={sending}>{sending ? 'Saving...' : 'Save material'}</button>
            <button type="button" disabled={sending} onClick={() => setEditing(null)}>Cancel</button>
          </div>
        </form>
      )}

      {!editing && error && <p className="error" role="alert">{error}</p>}
      {materials.length === 0 && <p>No materials yet.</p>}
      {materials.map((m) => (
        <article key={m.id} className="mb-4 rounded-md border border-line bg-surface p-4">
          <h2 className="mb-1">{m.title} <span className="status font-normal">{KINDS[m.kind]}</span></h2>
          <p className="text-sm text-muted">Added by {m.created_by.name}</p>
          <Markdown>{withMentions(m.description)}</Markdown>
          {m.kind !== 'CODE_SNIPPET' && /^https?:\/\//.test(m.content) ? (
            <a className="button" href={m.content} target="_blank" rel="noreferrer">Open</a>
          ) : (
            <pre className="mb-0">{m.content}</pre>
          )}
          {!editing && (isManager || (canAdd && m.created_by.id === me.id)) && (
            <div className="mt-4 flex flex-wrap items-center gap-4">
              {asking === m.id ? (
                <>
                  <span>Delete it for good?</span>
                  <button type="button" className="no" disabled={sending} onClick={() => handleDelete(m.id)}>Yes, delete it</button>
                  <button type="button" disabled={sending} onClick={() => setAsking(null)}>Go back</button>
                </>
              ) : (
                <>
                  <button type="button" disabled={sending} onClick={() => openForm(m)}>Edit</button>
                  <button type="button" disabled={sending} onClick={() => setAsking(m.id)}>Delete</button>
                </>
              )}
            </div>
          )}
        </article>
      ))}
    </div>
  )
}
