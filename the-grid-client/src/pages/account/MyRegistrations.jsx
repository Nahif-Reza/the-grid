import { useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const PATHS = { CONTEST: 'contests', SEMINAR: 'seminars' }
const STATUSES = { REGISTERED: 'Registered', CANCELLED: 'Cancelled', PAUSED: 'Paused by a ban' }
const card = 'mb-4 rounded-md border border-line bg-surface p-4'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

// A date without a time is read as UTC, so it must be shown as UTC to stay the same day.
function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { ...day, timeZone: 'UTC' })
}

export default function MyRegistrations() {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [now] = useState(() => new Date())
  const [asking, setAsking] = useState(null) // the registration whose cancelling is being confirmed
  const [sending, setSending] = useState(null)
  const [failed, setFailed] = useState({ id: null, message: '' })

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    async function load() {
      const list = await api('GET', `/me/registrations?page=${page}&size=10`)
      // A registration has only its event's id, and the title and payment details are in the event.
      const events = await Promise.all(
        list.items.map((r) =>
          api('GET', `/${PATHS[r.item_type]}/${r.item_id}`).catch((e) => {
            if (e.status === 404) return null // such as a contest of a session the Student is no longer in
            throw e
          }),
        ),
      )
      return { ...list, items: list.items.map((registration, i) => ({ registration, event: events[i] })) }
    }
    load()
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [page, signedIn])

  // Coming back from the payment page with the Back button can show this page as it was before paying.
  useEffect(() => {
    const onShow = (e) => { if (e.persisted) window.location.reload() }
    window.addEventListener('pageshow', onShow)
    return () => window.removeEventListener('pageshow', onShow)
  }, [])

  async function handlePay(id) {
    setSending(id)
    setFailed({ id: null, message: '' })
    try {
      const { gateway_url } = await api('POST', `/registrations/${id}/pay`)
      window.location.assign(gateway_url) // the button stays disabled while the browser leaves
    } catch (e) {
      setFailed({ id, message: e.message })
      setSending(null)
    }
  }

  async function handleCancel(id) {
    setSending(id)
    setFailed({ id: null, message: '' })
    try {
      const registration = await api('POST', `/registrations/${id}/cancel`)
      setData((old) => ({
        ...old,
        items: old.items.map((row) => (row.registration.id === id ? { ...row, registration } : row)),
      }))
    } catch (e) {
      setFailed({ id, message: e.message })
    }
    setAsking(null)
    setSending(null)
  }

  if (!me) return <Navigate to="/sign-in?next=/me/registrations" replace />
  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>

  const pages = Math.ceil(data.total / data.size)
  return (
    <div className="max-w-[680px]">
      <title>My registrations | The Grid</title>
      <h1>My registrations</h1>
      {data.items.length === 0 && (
        <p>No registrations yet. Look at the <Link to="/contests">contests</Link> and <Link to="/seminars">seminars</Link>.</p>
      )}
      {data.items.map(({ registration: r, event }) => {
        const active = r.status === 'REGISTERED' && event
        const unpaid = active && r.payment_status === 'UNPAID'
        const canPay = unpaid && event.payment_method !== 'OFFLINE' && new Date(event.end_time) > now
        const canCancel = active && r.payment_status !== 'PAID' && new Date(event.start_time) > now
        return (
          <article key={r.id} className={card}>
            <h2 className="mb-1">
              {event ? <Link to={`/${PATHS[r.item_type]}/${r.item_id}`}>{event.title}</Link> : 'This event is no longer visible to you'}
            </h2>
            {event && <p className="mb-2 text-sm text-muted">Starts {formatTime(event.start_time)}</p>}
            <p className="mb-0 flex flex-wrap gap-2">
              <span className="status">{r.item_type === 'CONTEST' ? 'Contest' : 'Seminar'}</span>
              <span className="status">{STATUSES[r.status]}</span>
              {r.payment_status && r.status !== 'CANCELLED' && (
                <span className="status">{r.payment_status === 'PAID' ? 'Paid' : 'Not paid'}</span>
              )}
            </p>
            {unpaid && (
              <p className="mt-4 mb-0">
                The fee is {event.amount} BDT.
                {event.payment_method !== 'ONLINE' &&
                  ` ${canPay ? 'Pay online, or in person' : 'Pay in person'} on ${formatDate(event.offline_payment_date)} at ${event.offline_payment_place}, before ${formatTime(event.payment_deadline)}.`}
              </p>
            )}
            {failed.id === r.id && <p className="error mt-4 mb-0" role="alert">{failed.message}</p>}
            {asking === r.id ? (
              <div className="mt-4 flex flex-wrap items-center gap-4">
                <span>Cancel this registration?</span>
                <button type="button" className="no" disabled={sending !== null} onClick={() => handleCancel(r.id)}>
                  {sending === r.id ? 'Cancelling...' : 'Yes, cancel it'}
                </button>
                <button type="button" disabled={sending !== null} onClick={() => setAsking(null)}>Go back</button>
              </div>
            ) : (
              (canPay || canCancel) && (
                <div className="mt-4 flex flex-wrap gap-4">
                  {canPay && (
                    <button type="button" disabled={sending !== null} onClick={() => handlePay(r.id)}>
                      {sending === r.id ? 'Opening the payment page...' : 'Pay online'}
                    </button>
                  )}
                  {canCancel && (
                    <button type="button" disabled={sending !== null} onClick={() => setAsking(r.id)}>Cancel registration</button>
                  )}
                </div>
              )
            )}
          </article>
        )
      })}
      {pages > 1 && (
        <div className="mt-8 flex items-center justify-center gap-4">
          <button type="button" disabled={page <= 1} onClick={() => setParams({ page: page - 1 })}>Previous</button>
          <span>Page {page} of {pages}</span>
          <button type="button" disabled={page >= pages} onClick={() => setParams({ page: page + 1 })}>Next</button>
        </div>
      )}
    </div>
  )
}
