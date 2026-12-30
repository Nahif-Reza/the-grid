import { useEffect, useState } from 'react'
import { Link, Navigate, useOutletContext, useParams, useSearchParams } from 'react-router'
import { api } from '../../api'

const STATUSES = {
  PENDING: 'Waiting for approval',
  APPROVED: 'Approved',
  CONFIRMED: 'Enrolled',
  REJECTED: 'Rejected',
  PAUSED: 'Paused by a ban',
}
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

export default function SessionMembers() {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const { id } = useParams()
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const status = params.get('status') ?? ''
  const [session, setSession] = useState(null)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads the list again
  const [sending, setSending] = useState(false)
  const [sendError, setSendError] = useState('')

  const path = `/sessions/${id}/enrollments?page=${page}&size=20${status && `&status=${encodeURIComponent(status)}`}`

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    Promise.all([api('GET', `/sessions/${id}`), api('GET', path)])
      .then(([result, list]) => {
        if (ignore) return
        setSession(result)
        setData(list)
        setError('')
      })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [id, path, signedIn, version])

  function setFilter(name, value) {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  async function decide(enrollmentId, approve) {
    setSending(true)
    setSendError('')
    try {
      await api('POST', `/enrollments/${enrollmentId}/decide`, { approve })
    } catch (e) {
      setSendError(e.message)
    }
    setVersion((v) => v + 1) // also after an error: someone else may have decided
    setSending(false)
  }

  if (!me) return <Navigate to={`/sign-in?next=/manage/sessions/${id}/members`} replace />
  if (!session) return error ? <p className="error" role="alert">{error}</p> : <p>Loading...</p>

  const canDecide =
    me.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR') ||
    me.active_scopes.some((s) => s.role === 'EXECUTIVE' && s.target_type === 'SESSION' && s.target_id === session.id)
  const pages = data ? Math.ceil(data.total / data.size) : 0
  return (
    <>
      <title>{`Members of ${session.name} | The Grid`}</title>
      <h1>Members of {session.name}</h1>
      <p><Link className="button" to={`/sessions/${id}`}>See {session.name}</Link></p>
      <div className="mb-4 max-w-[300px]">
        <label htmlFor="status">Status</label>
        <select id="status" value={status} onChange={(e) => setFilter('status', e.target.value)}>
          <option value="">All</option>
          {Object.entries(STATUSES).map(([value, text]) => <option key={value} value={value}>{text}</option>)}
        </select>
      </div>
      {(error || sendError) && <p className="error" role="alert">{error || sendError}</p>}
      {data && !error && (
        <>
          <p className="text-muted">{data.total} {data.total === 1 ? 'Student' : 'Students'}</p>
          {data.items.length > 0 && (
            <div className="relative overflow-x-auto">
              <table>
                <thead>
                  <tr><th>Student ID</th><th>Name</th><th>Enrolled</th><th>Status</th>{canDecide && <th><span className="sr-only">Actions</span></th>}</tr>
                </thead>
                <tbody>
                  {data.items.map((e) => (
                    <tr key={e.id}>
                      <td>{e.student_id}</td>
                      <td><Link to={`/users/${e.student.id}`}>{e.student.name}</Link></td>
                      <td className="whitespace-nowrap">{formatTime(e.enrolled_at)}</td>
                      <td>{STATUSES[e.status]}{e.decided_by && <div className="text-sm text-muted">by {e.decided_by.name}</div>}</td>
                      {canDecide && (
                        <td>
                          <div className="flex justify-end gap-2">
                            {(e.status === 'PENDING' || e.status === 'REJECTED') && (
                              <button type="button" className="yes" disabled={sending} onClick={() => decide(e.id, true)}>Approve</button>
                            )}
                            {(e.status === 'PENDING' || e.status === 'APPROVED') && (
                              <button type="button" className="no" disabled={sending} onClick={() => decide(e.id, false)}>Reject</button>
                            )}
                          </div>
                        </td>
                      )}
                    </tr>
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
