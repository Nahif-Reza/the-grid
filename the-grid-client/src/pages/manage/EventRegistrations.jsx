import { Fragment, useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext, useParams, useSearchParams } from 'react-router'
import { api } from '../../api'

const STATUSES = { REGISTERED: 'Registered', CANCELLED: 'Cancelled', PAUSED: 'Paused by a ban' }
const PAYMENTS = { PAID: 'Paid', UNPAID: 'Not paid' }
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

// `item` is 'contests' or 'seminars', from the route
export default function EventRegistrations({ item }) {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const { id } = useParams()
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const studentId = params.get('student_id') ?? ''
  const status = params.get('status') ?? ''
  const payment = params.get('payment_status') ?? ''
  const [event, setEvent] = useState(null)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [now] = useState(() => new Date())
  const [version, setVersion] = useState(0) // changing it loads the list again
  const [open, setOpen] = useState(null) // the registration whose answers and payments are shown
  const [asking, setAsking] = useState(null) // the payment whose undoing is being confirmed
  const [sending, setSending] = useState(false)
  const [sendError, setSendError] = useState('')

  const query = new URLSearchParams({ page, size: 20 })
  if (studentId) query.set('student_id', studentId)
  if (status) query.set('status', status)
  if (payment) query.set('payment_status', payment)
  const path = `/${item}/${id}/registrations?${query}`

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    Promise.all([api('GET', `/${item}/${id}`), api('GET', path)])
      .then(([result, list]) => {
        if (ignore) return
        setEvent(result)
        setData(list)
        setError('')
      })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [item, id, path, signedIn, version])

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  async function send(url) {
    setSending(true)
    setSendError('')
    try {
      await api('POST', url)
    } catch (e) {
      setSendError(e.message)
    }
    setVersion((v) => v + 1) // also after an error: someone else may have changed it
    setAsking(null)
    setSending(false)
  }

  if (!me) return <Navigate to={`/sign-in?next=/manage/${item}/${id}/registrations`} replace />
  if (!event) return error ? <p className="error" role="alert">{error}</p> : <p>Loading...</p>

  const paid = event.fee_type === 'PAID'
  const takesOffline = paid && event.payment_method !== 'ONLINE'
  const late = takesOffline && new Date(event.payment_deadline) <= now
  const pages = data ? Math.ceil(data.total / data.size) : 0
  return (
    <>
      <title>{`Registrations of ${event.title} | The Grid`}</title>
      <h1>Registrations of {event.title}</h1>
      <p className="flex flex-wrap gap-4">
        <Link className="button" to={`/${item}/${id}`}>See {event.title}</Link>
        <Link className="button" to={`/manage/${item}/${id}`}>Edit</Link>
      </p>
      <div className="mb-4 grid items-end gap-4 sm:grid-cols-3">
        <form className="flex items-end gap-2" onSubmit={(e) => { e.preventDefault(); setFilter('student_id', e.currentTarget.elements.student_id.value.trim()) }}>
          <div className="min-w-0 grow">
            <label htmlFor="student_id">Student ID</label>
            <input id="student_id" name="student_id" defaultValue={studentId} inputMode="numeric" maxLength={20} />
          </div>
          <button>Search</button>
        </form>
        <div>
          <label htmlFor="status">Status</label>
          <select id="status" value={status} onChange={(e) => setFilter('status', e.target.value)}>
            <option value="">All</option>
            {Object.entries(STATUSES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
          </select>
        </div>
        {paid && (
          <div>
            <label htmlFor="payment">Payment</label>
            <select id="payment" value={payment} onChange={(e) => setFilter('payment_status', e.target.value)}>
              <option value="">All</option>
              {Object.entries(PAYMENTS).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
            </select>
          </div>
        )}
      </div>
      {late && <p>The payment deadline passed on {formatTime(event.payment_deadline)}. <Link to={`/manage/${item}/${id}`}>Extend it</Link> to mark more payments.</p>}
      {(error || sendError) && <p className="error" role="alert">{error || sendError}</p>}
      {data && !error && (
        <>
          <p className="text-muted">{data.total} {data.total === 1 ? 'registration' : 'registrations'}</p>
          {data.items.length > 0 && (
            <div className="relative overflow-x-auto">
              <table>
                <thead>
                  <tr>
                    <th>Student ID</th><th>Name</th><th>Registered</th><th>Status</th>{paid && <th>Payment</th>}
                    <th><span className="sr-only">Actions</span></th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((r) => (
                    <Fragment key={r.id}>
                      <tr>
                        <td>{r.student_id}</td>
                        <td><Link to={`/users/${r.student.id}`}>{r.student.name}</Link></td>
                        <td className="whitespace-nowrap">{formatTime(r.registered_at)}</td>
                        <td>{STATUSES[r.status]}</td>
                        {paid && <td>{PAYMENTS[r.payment_status]}</td>}
                        <td>
                          <div className="flex justify-end gap-2">
                            {takesOffline && !late && r.status === 'REGISTERED' && r.payment_status === 'UNPAID' && (
                              <button type="button" className="yes whitespace-nowrap" disabled={sending} onClick={() => send(`/registrations/${r.id}/payments/offline`)}>
                                Mark as paid
                              </button>
                            )}
                            <button type="button" aria-expanded={open === r.id} onClick={() => setOpen(open === r.id ? null : r.id)}>Details</button>
                          </div>
                        </td>
                      </tr>
                      {open === r.id && (
                        <tr>
                          <td colSpan={paid ? 6 : 5}>
                            <h2 className="mb-2 text-base">Answers</h2>
                            {r.answers.length === 0 && <p>No answers.</p>}
                            <dl className="mb-4 grid gap-x-4 gap-y-2 sm:grid-cols-[240px_1fr]">
                              {r.answers.map((a) => (
                                <Fragment key={a.field_id}>
                                  <dt className="wrap-anywhere text-muted">{a.label}</dt>
                                  <dd className="wrap-anywhere whitespace-pre-line">{a.field_type === 'CHECKBOX' ? (a.value === 'true' ? 'Yes' : 'No') : a.value}</dd>
                                </Fragment>
                              ))}
                            </dl>
                            {paid && (
                              <>
                                <h2 className="mb-2 text-base">Payments</h2>
                                {r.payments.length === 0 && <p>No payments.</p>}
                                {r.payments.map((p) => (
                                  <div key={p.id} className="mb-2 flex flex-wrap items-center gap-4">
                                    <span>
                                      {p.amount} BDT, {p.method === 'ONLINE' ? 'online' : 'in person'}
                                      {p.paid_at && `, ${formatTime(p.paid_at)}`}
                                      {p.marked_by && `, marked by ${p.marked_by.name}`}
                                      {p.transaction_id && `, transaction ${p.transaction_id}`}
                                    </span>
                                    <span className="status">{{ SUCCESS: 'Received', FAILED: 'Not completed', UNDONE: 'Undone' }[p.status]}</span>
                                    {p.undone_by && <span className="text-muted">by {p.undone_by.name}</span>}
                                    {p.status === 'SUCCESS' && (asking === p.id ? (
                                      <>
                                        <span>Undo this payment? The registration may become unpaid.</span>
                                        <button type="button" className="no" disabled={sending} onClick={() => send(`/payments/${p.id}/undo`)}>Yes, undo it</button>
                                        <button type="button" disabled={sending} onClick={() => setAsking(null)}>Go back</button>
                                      </>
                                    ) : (
                                      <button type="button" disabled={sending} onClick={() => setAsking(p.id)}>Undo</button>
                                    ))}
                                  </div>
                                ))}
                              </>
                            )}
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {(pages > 1 || page > 1) && (
            <div className="mt-8 flex items-center justify-center gap-4">
              <button type="button" disabled={page <= 1} onClick={() => setFilter('page', page - 1)}>Previous</button>
              <span>Page {page} of {Math.max(pages, page)}</span>
              <button type="button" disabled={page >= pages} onClick={() => setFilter('page', page + 1)}>Next</button>
            </div>
          )}
        </>
      )}
    </>
  )
}
