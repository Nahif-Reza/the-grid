import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const TYPES = { TEXT_BOX: 'Text', CHECKBOX: 'Tick box', SELECTION: 'Choose one' }
const MAX = 30

// `item` is 'contests' or 'seminars', from the route
export default function FormBuilder({ item }) {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const { id } = useParams()
  const [event, setEvent] = useState(null)
  const [published, setPublished] = useState(false)
  const [fields, setFields] = useState([]) // `options` is one text here, with an option on each line
  const nextKey = useRef(0)
  const [loadError, setLoadError] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)
  const [savedFields, setSavedFields] = useState(fields) // `fields` as the server has them

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    Promise.all([api('GET', `/${item}/${id}`), api('GET', `/${item}/${id}/form`)])
      .then(([result, form]) => {
        if (ignore) return
        setEvent(result)
        setPublished(form.is_published)
        const loaded = form.fields.map((f) => ({ ...f, key: nextKey.current++, options: f.options?.join('\n') ?? '' }))
        setFields(loaded)
        setSavedFields(loaded)
      })
      .catch((e) => { if (!ignore) setLoadError(e.message) })
    return () => { ignore = true }
  }, [item, id, signedIn])

  function change(next) {
    setFields(next)
    setSaved(false)
  }

  const setField = (key, value) => change(fields.map((f) => (f.key === key ? { ...f, ...value } : f)))

  function move(index, by) {
    const next = [...fields]
    const [field] = next.splice(index, 1)
    next.splice(index + by, 0, field)
    change(next)
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setSending(true)
    setError('')
    setSaved(false)
    try {
      await api('PUT', `/${item}/${id}/form`, {
        fields: fields.map(({ label, field_type, options, is_required }) => ({
          label,
          field_type,
          is_required,
          options: field_type === 'SELECTION' ? options.split('\n').map((o) => o.trim()).filter(Boolean) : null,
        })),
      })
      setSaved(true)
      setSavedFields(fields)
    } catch (err) {
      setError(err.message)
    }
    setSending(false)
  }

  if (!me) return <Navigate to={`/sign-in?next=/manage/${item}/${id}/form`} replace />
  if (loadError) return <p className="error" role="alert">{loadError}</p>
  if (!event) return <p>Loading...</p>

  const unsaved = fields !== savedFields
  const targetType = item === 'contests' ? 'CONTEST' : 'SEMINAR'
  const canManage =
    me.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR') ||
    me.active_scopes.some((s) => s.role === 'EXECUTIVE' && s.target_type === targetType && s.target_id === event.id)
  const trainsIt =
    Boolean(event.session_id) &&
    me.active_scopes.some((s) => s.role === 'TRAINER' && s.target_type === 'SESSION' && s.target_id === event.session_id)
  if (!canManage && !trainsIt) return <p className="error" role="alert">You don't have permission to do this.</p>

  return (
    <div className="max-w-[680px]">
      <title>{`Questions of ${event.title} | The Grid`}</title>
      <h1>Questions of {event.title}</h1>
      <p>
        {published
          ? "It is published, so the questions can't be changed."
          : "Students answer these when they register. The name, email and Student ID are already known, so don't ask for them."}
      </p>

      {published ? (
        <>
          {fields.length === 0 && <p>It has no questions.</p>}
          <ol>
            {fields.map((f) => (
              <li key={f.key} className="mb-2">
                {f.label} <span className="status">{TYPES[f.field_type]}</span> {f.is_required && <span className="status">Required</span>}
                {f.options && <div className="text-muted">{f.options.split('\n').join(', ')}</div>}
              </li>
            ))}
          </ol>
        </>
      ) : (
        <form className="mb-8 grid gap-4" onSubmit={handleSubmit}>
          {fields.length === 0 && <p className="mb-0">No questions yet. You can leave it like this.</p>}
          {fields.map((f, i) => (
            <fieldset key={f.key} className="grid gap-4 rounded-md border border-line bg-surface p-4">
              <legend className="sr-only">Question {i + 1}</legend>
              <div className="grid gap-4 sm:grid-cols-[1fr_180px]">
                <div>
                  <label htmlFor={`label-${f.key}`}>Question {i + 1}</label>
                  <input id={`label-${f.key}`} value={f.label} maxLength={200} required onChange={(e) => setField(f.key, { label: e.target.value })} />
                </div>
                <div>
                  <label htmlFor={`type-${f.key}`}>Answer</label>
                  <select id={`type-${f.key}`} value={f.field_type} onChange={(e) => setField(f.key, { field_type: e.target.value })}>
                    {Object.entries(TYPES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
                  </select>
                </div>
              </div>
              {f.field_type === 'SELECTION' && (
                <div>
                  <label htmlFor={`options-${f.key}`}>Options, one on each line</label>
                  <textarea id={`options-${f.key}`} className="min-h-20" value={f.options} required onChange={(e) => setField(f.key, { options: e.target.value })} />
                </div>
              )}
              <label className="mb-0 flex items-center gap-2">
                <input type="checkbox" checked={f.is_required} onChange={(e) => setField(f.key, { is_required: e.target.checked })} />
                {f.field_type === 'CHECKBOX' ? 'It must be ticked' : 'Required'}
              </label>
              <div className="flex flex-wrap gap-2">
                <button type="button" disabled={i === 0} onClick={() => move(i, -1)}>Move up</button>
                <button type="button" disabled={i === fields.length - 1} onClick={() => move(i, 1)}>Move down</button>
                <button type="button" onClick={() => change(fields.filter((x) => x.key !== f.key))}>Remove</button>
              </div>
            </fieldset>
          ))}
          <div className="flex flex-wrap items-center gap-4">
            <button
              type="button"
              disabled={fields.length >= MAX}
              onClick={() => change([...fields, { key: nextKey.current++, label: '', field_type: 'TEXT_BOX', options: '', is_required: false }])}
            >
              Add a question
            </button>
            {fields.length >= MAX && <span className="text-muted">{MAX} questions at most</span>}
          </div>
          {error && <p className="error mb-0" role="alert">{error}</p>}
          <div className="flex flex-wrap items-center gap-4">
            <button className="primary" disabled={sending}>{sending ? 'Saving...' : 'Save questions'}</button>
            <span role="status">{saved && !unsaved && 'Saved.'}</span>
          </div>
        </form>
      )}

      {unsaved ? (
        <p>Save the questions before you leave{canManage && ' or publish'}.</p>
      ) : canManage ? (
        <Link className="button" to={`/manage/${item}/${id}`}>{published ? 'Edit' : 'Edit or publish'} {event.title}</Link>
      ) : (
        <p>{!published && 'The Manager or an Advisor publishes it. '}<Link className="button" to={`/${item}/${id}`}>See {event.title}</Link></p>
      )}
    </div>
  )
}
