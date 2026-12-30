import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useOutletContext } from 'react-router'
import { api } from '../../api'

const HEADINGS = {
  club: ['Club details', 'Club details'],
  fame: ['Add to the Hall of Fame', 'Edit a Hall of Fame entry'],
  history: ['Add a past contest', 'Edit a past contest'],
}
const MAX_PHOTOS = 50
const IMAGES = 'image/jpeg,image/png,image/gif,image/webp'
const hint = 'mt-1 mb-0 text-sm text-muted'
const card = 'mb-2 flex flex-wrap items-center justify-between gap-4 rounded-md border border-line bg-surface p-4'

async function upload(file) {
  if (!file.type.startsWith('image/')) throw new Error(`${file.name} is not an image.`)
  const body = new FormData()
  body.append('file', file)
  return (await api('POST', '/uploads', body)).url
}

export default function ClubPages() {
  const { me } = useOutletContext()
  const isManager = Boolean(me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR'))
  const [data, setData] = useState(null) // { fame, history, contests }
  const [loadError, setLoadError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads everything again
  const [kind, setKind] = useState('') // 'club', 'fame' or 'history' while a form is open
  const [entry, setEntry] = useState(null) // the entry being edited, null for a new one
  const [contest, setContest] = useState(null) // the external contest that is being moved to the History page
  const [person, setPerson] = useState(null) // { id, name } of the account linked to a Hall of Fame entry
  const [photos, setPhotos] = useState([]) // the photos to keep
  const [search, setSearch] = useState('')
  const [found, setFound] = useState(null)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const description = useRef(null)
  const [mention, setMention] = useState(null) // what is being typed after an @
  const [people, setPeople] = useState([])

  useEffect(() => {
    if (!isManager) return
    let ignore = false
    Promise.all([
      api('GET', '/hall-of-fame'),
      api('GET', '/history'),
      // shortcut: only the newest 100 past external contests can be moved
      api('GET', '/contests?category=EXTERNAL&upcoming=false&size=100'),
    ])
      .then(([fame, history, contests]) => { if (!ignore) { setData({ fame, history, contests: contests.items }); setLoadError('') } })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [isManager, version])

  useEffect(() => {
    if (search.trim().length < 2) return
    let ignore = false
    const timer = setTimeout(() => {
      api('GET', `/users?size=10&q=${encodeURIComponent(search.trim())}`)
        .then((result) => { if (!ignore) setFound(result.items) })
        .catch((e) => { if (!ignore) setError(e.message) })
    }, 250)
    return () => {
      ignore = true
      clearTimeout(timer)
    }
  }, [search])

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

  function openForm(newKind, newEntry = null) {
    setKind(newKind)
    setEntry(newEntry)
    setContest(null)
    setPerson(newEntry?.user_id ? { id: newEntry.user_id, name: newEntry.name } : null)
    setPhotos(newEntry?.images?.map((i) => i.image) ?? [])
    setSearch('')
    setFound(null)
    setMention(null)
    setPeople([])
    setError('')
    setMessage('')
  }

  // Choosing a contest fills in the form with it.
  async function chooseContest(id) {
    setMention(null)
    setPeople([])
    if (!id) return setContest(null)
    setSending(true)
    setError('')
    try {
      setContest(await api('GET', `/contests/${id}`))
    } catch (e) {
      setError(e.message)
    }
    setSending(false)
  }

  async function save(elements) {
    const text = (name) => elements[name].value.trim()
    if (kind === 'club') return api('PUT', '/club-info', { description: text('description') })

    if (kind === 'fame') {
      const body = {
        name: text('name'),
        codeforces_profile: text('codeforces_profile'),
        description: text('description'),
        user_id: person?.id ?? null,
      }
      const file = elements.picture.files[0]
      if (file) body.picture = await upload(file)
      return entry ? api('PATCH', `/hall-of-fame/${entry.id}`, body) : api('POST', '/hall-of-fame', body)
    }

    const files = [...elements.photos.files]
    if (photos.length + files.length > MAX_PHOTOS) throw new Error(`At most ${MAX_PHOTOS} photos. You chose ${photos.length + files.length}.`)
    const body = {
      entry_type: elements.entry_type.value,
      title: text('title'),
      year: Number(elements.year.value),
      results: text('results') || null,
      description: text('description'),
    }
    const cover = elements.cover.files[0]
    if (cover) body.cover_photo = await upload(cover)
    else if (elements.remove_cover?.checked) body.cover_photo = null
    else if (contest) body.cover_photo = contest.cover_photo
    if (!entry || files.length > 0 || photos.length !== entry.images.length) {
      body.images = [...photos]
      for (const file of files) body.images.push(await upload(file)) // one by one: photos can be large
    }
    if (entry) return api('PATCH', `/history-entries/${entry.id}`, body)
    return api('POST', '/history-entries', { ...body, external_contest_id: contest?.id ?? null })
  }

  async function handleSubmit(e) {
    e.preventDefault()
    const { elements } = e.currentTarget
    setSending(true)
    setError('')
    try {
      await save(elements)
      openForm('')
      setMessage('Saved.')
      setVersion((v) => v + 1)
    } catch (err) {
      setError(err.message)
    }
    setSending(false)
  }

  if (!me) return <Navigate to="/sign-in?next=/manage/club" replace />
  if (!isManager) return <p className="error" role="alert">You don't have permission to do this.</p>
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (!data) return <p>Loading...</p>

  const { fame, history, contests } = data
  if (kind) {
    const heading = HEADINGS[kind][entry ? 1 : 0]
    const initial = entry ?? (kind === 'club' ? history.club_info : null) ?? contest ?? {}
    const year = entry?.year ?? contest?.contest_date.slice(0, 4)
    const oldCover = initial.cover_photo
    return (
      <div className="max-w-[680px]">
        <title>{`${heading} | The Grid`}</title>
        <h1>{heading}</h1>
        <form className="grid gap-4" onSubmit={handleSubmit}>
          <div className="grid gap-4" inert={sending}>
            {kind === 'history' && !entry && (
              <div>
                <label htmlFor="contest">Move a contest from the Contests page (optional)</label>
                <select id="contest" value={contest?.id ?? ''} onChange={(e) => chooseContest(e.target.value)} aria-describedby="contest_hint">
                  <option value="">No, write a new entry</option>
                  {contests.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
                </select>
                <p id="contest_hint" className={hint}>Only external contests that are over. It fills in the form, replacing what you wrote.</p>
              </div>
            )}
            {/* The key fills in the inputs again when a contest is chosen. */}
            <div key={contest?.id ?? 'none'} className="grid gap-4">
              {kind === 'fame' && (
                <>
                  <div>
                    <label htmlFor="name">Name</label>
                    <input id="name" name="name" defaultValue={initial.name} maxLength={100} required />
                  </div>
                  <div>
                    <label htmlFor="codeforces_profile">Codeforces profile</label>
                    <input id="codeforces_profile" name="codeforces_profile" type="url" defaultValue={initial.codeforces_profile} placeholder="https://codeforces.com/profile/" required />
                  </div>
                  <div>
                    <label htmlFor="picture">{entry ? 'New picture (optional)' : 'Picture'}</label>
                    <input id="picture" name="picture" type="file" accept={IMAGES} required={!entry} />
                    {entry && <img src={entry.picture} alt="The picture now" className="mt-2 size-24 rounded-md border border-line object-cover" />}
                  </div>
                  {person ? (
                    <p className="mb-0 flex flex-wrap items-center gap-4">
                      <span>Linked to the account of <Link to={`/users/${person.id}`}>{person.name}</Link></span>
                      <button type="button" onClick={() => setPerson(null)}>Remove the link</button>
                    </p>
                  ) : (
                    <div>
                      <label htmlFor="person">Their account on this website (optional)</label>
                      <input id="person" type="search" value={search} autoComplete="off" placeholder="Name, email or Student ID" onChange={(e) => { setSearch(e.target.value); setFound(null) }} />
                      {found && (
                        <div className="mt-2 flex flex-wrap gap-2" role="group" aria-label="People found">
                          {found.length === 0 && 'Nobody found.'}
                          {found.map((u) => <button key={u.id} type="button" onClick={() => setPerson(u)}>{u.name} ({u.email})</button>)}
                        </div>
                      )}
                    </div>
                  )}
                </>
              )}
              {kind === 'history' && (
                <>
                  <div>
                    <label htmlFor="title">Title</label>
                    <input id="title" name="title" defaultValue={initial.title} maxLength={200} required />
                  </div>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <div>
                      <label htmlFor="entry_type">Type</label>
                      <select id="entry_type" name="entry_type" defaultValue={initial.entry_type}>
                        <option>ICPC</option>
                        <option>IUPC</option>
                      </select>
                    </div>
                    <div>
                      <label htmlFor="year">Year</label>
                      <input id="year" name="year" type="number" min="1990" max="2200" defaultValue={year} required />
                    </div>
                  </div>
                  <div>
                    <label htmlFor="results">Results (optional)</label>
                    <textarea id="results" name="results" className="min-h-20" defaultValue={initial.results ?? ''} />
                  </div>
                </>
              )}
              <div>
                <label htmlFor="description">{kind === 'club' ? 'About the club' : 'Description'}</label>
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
              {kind === 'history' && (
                <>
                  <div>
                    <label htmlFor="cover">{oldCover ? 'New cover photo' : 'Cover photo'} (optional)</label>
                    <input id="cover" name="cover" type="file" accept={IMAGES} />
                    {oldCover && (
                      <div className="mt-2 flex flex-wrap items-center gap-4">
                        <img src={oldCover} alt="The cover now" className="h-20 rounded-md object-cover" />
                        <label className="mb-0 flex items-center gap-2">
                          <input name="remove_cover" type="checkbox" /> Remove it
                        </label>
                      </div>
                    )}
                  </div>
                  <div>
                    <label htmlFor="photos">Add photos (optional)</label>
                    <input id="photos" name="photos" type="file" accept={IMAGES} multiple />
                    {photos.length > 0 && (
                      <div className="mt-2 grid grid-cols-2 gap-4 sm:grid-cols-4">
                        {photos.map((url, i) => (
                          <div key={url}>
                            <img src={url} alt={`Photo ${i + 1}`} className="mb-2 aspect-video w-full rounded-md object-cover" />
                            <button type="button" aria-label={`Remove photo ${i + 1}`} onClick={() => setPhotos(photos.filter((x) => x !== url))}>Remove</button>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
          {error && <p className="error mb-0" role="alert">{error}</p>}
          <div className="flex gap-4">
            <button className="primary" disabled={sending}>{sending ? 'Saving...' : 'Save'}</button>
            <button type="button" disabled={sending} onClick={() => openForm('')}>Cancel</button>
          </div>
        </form>
      </div>
    )
  }

  return (
    <div className="max-w-[680px]">
      <title>Club pages | The Grid</title>
      <h1>Club pages</h1>
      <p role="status">{message}</p>

      <section className="mb-8">
        <h2>Club details</h2>
        <p>The text at the top of the <Link to="/history">History page</Link>. {!history.club_info && 'Nothing has been written yet.'}</p>
        <button type="button" onClick={() => openForm('club')}>Edit the club details</button>
      </section>

      <section className="mb-8">
        <h2>Hall of Fame</h2>
        {fame.length === 0 && <p>Nobody has been added yet.</p>}
        {fame.map((f) => (
          <div key={f.id} className={card}>
            <span className="min-w-0 wrap-anywhere">{f.name}</span>
            <button type="button" aria-label={`Edit ${f.name}`} onClick={() => openForm('fame', f)}>Edit</button>
          </div>
        ))}
        <button type="button" className="mt-2" onClick={() => openForm('fame')}>Add a person</button>
      </section>

      <section>
        <h2>Past contests</h2>
        {history.entries.length === 0 && <p>No past contests yet.</p>}
        {history.entries.map((h) => (
          <div key={h.id} className={card}>
            <span className="min-w-0 wrap-anywhere">{h.title} <span className="status">{h.entry_type}</span> <span className="status">{h.year}</span></span>
            <button type="button" aria-label={`Edit ${h.title}`} onClick={() => openForm('history', h)}>Edit</button>
          </div>
        ))}
        <button type="button" className="mt-2" onClick={() => openForm('history')}>Add a past contest</button>
      </section>
    </div>
  )
}
