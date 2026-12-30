import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const HANDLES = {
  CODEFORCES: { field: 'codeforces_handle', name: 'Codeforces' },
  VJUDGE: { field: 'vjudge_handle', name: 'Vjudge' },
}
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

// `item` is 'contests' or 'seminars', from the route
export default function EventRegistration({ item }) {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const { id } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [now] = useState(() => new Date())
  const [sending, setSending] = useState(false)
  const [sendError, setSendError] = useState('')

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    Promise.all([api('GET', `/${item}/${id}`), api('GET', `/${item}/${id}/form`)])
      .then(([event, form]) => { if (!ignore) { setData({ event, form }); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [item, id, signedIn])

  async function handleSubmit(e) {
    e.preventDefault()
    const { elements } = e.currentTarget
    const answers = data.form.fields.map((field) => {
      const input = elements[`field-${field.id}`]
      return { field_id: field.id, value: field.field_type === 'CHECKBOX' ? String(input.checked) : input.value.trim() || null }
    })
    setSending(true)
    setSendError('')
    try {
      await api('POST', `/${item}/${id}/registrations`, { answers })
      navigate('/me/registrations')
    } catch (err) {
      setSendError(err.message)
      setSending(false)
    }
  }

  if (!me) return <Navigate to={`/sign-in?next=/${item}/${id}/register`} replace />
  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>

  const { event, form } = data
  const deadline = event.registration_deadline ?? event.start_time // a seminar takes registrations until it starts
  const handle = HANDLES[event.judge]
  let blocked = ''
  if (event.my_registration && event.my_registration.status !== 'CANCELLED') {
    blocked = <>You are already registered. <Link className="button" to="/me/registrations">My registrations</Link></>
  } else if (!me.student_profile) blocked = 'Only Students can register.'
  else if (me.is_banned) blocked = <>You can't register while you are banned. <Link className="button" to="/me/bans">My bans</Link></>
  else if (!form.is_published) blocked = "Registration isn't open yet."
  else if (new Date(deadline) <= now) blocked = `Registration closed on ${formatTime(deadline)}.`
  else if (handle && !me.student_profile[handle.field]) {
    blocked = <>You need a {handle.name} handle for this contest. <Link to="/me">Add it to your profile</Link>, then come back.</>
  }

  return (
    <div className="max-w-[680px]">
      <title>{`Register for ${event.title} | The Grid`}</title>
      <h1>Register for {event.title}</h1>
      <p className="text-muted">
        Starts {formatTime(event.start_time)}.
        {event.fee_type === 'PAID' && ` The fee is ${event.amount} BDT. You pay after registering.`}
      </p>

      {blocked ? (
        <p>{blocked}</p>
      ) : (
        <form className="mb-4 grid gap-4" onSubmit={handleSubmit}>
          {form.fields.map(({ id: fieldId, label, field_type, options, is_required }) => {
            const name = `field-${fieldId}`
            const text = is_required ? label : `${label} (optional)`
            if (field_type === 'CHECKBOX') {
              return (
                <div key={fieldId} className="flex items-start gap-2">
                  <input id={name} name={name} type="checkbox" required={is_required} className="mt-0.5 shrink-0" />
                  <label htmlFor={name} className="mb-0 min-w-0 wrap-anywhere">{text}</label>
                </div>
              )
            }
            return (
              <div key={fieldId}>
                <label htmlFor={name} className="wrap-anywhere">{text}</label>
                {field_type === 'SELECTION' ? (
                  <select id={name} name={name} defaultValue="" required={is_required}>
                    <option value="" disabled={is_required}>Choose</option>
                    {options.map((option) => <option key={option} value={option}>{option}</option>)}
                  </select>
                ) : (
                  <textarea id={name} name={name} className="min-h-20" maxLength={2000} required={is_required} />
                )}
              </div>
            )
          })}
          {sendError && <p className="error mb-0" role="alert">{sendError}</p>}
          <div>
            <button className="primary" disabled={sending}>{sending ? 'Registering...' : 'Register'}</button>
          </div>
        </form>
      )}
      <Link className="button" to={`/${item}/${id}`}>Back to {event.title}</Link>
    </div>
  )
}
