import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Link, useOutletContext, useParams } from 'react-router'
import { api } from '../../api'

const TYPES = {
  WEEKLY: 'Weekly',
  MONTHLY: 'Monthly',
  BATTLE_OF_INTELLECTS: 'Battle of Intellects',
  SELECTION: 'Selection',
  SESSION_SPECIFIC: 'Session specific',
  LONG: 'Long',
}
const JUDGES = { CODEFORCES: 'Codeforces', VJUDGE: 'Vjudge' }
const METHODS = { ONLINE: 'Online', OFFLINE: 'In person', HYBRID: 'Online or in person' }
const facts = 'mb-8 grid gap-x-4 gap-y-2 rounded-md border border-line bg-surface p-4 sm:grid-cols-[180px_1fr]'
const term = 'text-muted'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

// A date without a time is read as UTC, so it must be shown as UTC to stay the same day.
function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { ...day, timeZone: 'UTC' })
}

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
}

export default function Contest() {
  const { me } = useOutletContext()
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [standings, setStandings] = useState([])
  const [error, setError] = useState('')
  const [now] = useState(() => new Date())

  useEffect(() => {
    let ignore = false
    Promise.all([api('GET', `/contests/${id}`), api('GET', `/contests/${id}/standings`)])
      .then(([contest, rows]) => {
        if (ignore) return
        setData(contest)
        setStandings(rows)
        setError('')
      })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [id])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>

  const internal = data.category === 'INTERNAL'
  // 'REGISTERED', 'PAUSED' or null. After a cancelled registration, the Student may register again.
  const registered = data.my_registration?.status === 'CANCELLED' ? null : data.my_registration?.status
  const isStudent = me?.roles.some((r) => r.role === 'STUDENT')
  const registerPath = `/contests/${id}/register`
  const canManage =
    me?.roles.some((r) => r.role === 'MANAGER' || r.role === 'ADVISOR') ||
    me?.active_scopes.some((s) => s.role === 'EXECUTIVE' && s.target_type === 'CONTEST' && s.target_id === data.id)
  const trainsIt =
    Boolean(data.session_id) &&
    me?.active_scopes.some((s) => s.role === 'TRAINER' && s.target_type === 'SESSION' && s.target_id === data.session_id)
  let blocked = ''
  if (new Date(data.registration_deadline) <= now) blocked = `Registration closed on ${formatTime(data.registration_deadline)}`
  else if (me?.is_banned) blocked = "You can't register while you are banned"

  const links = internal
    ? [{ label: `Contest on ${JUDGES[data.judge]}`, url: data.link }]
    : [
        ...data.links,
        { label: 'Standings', url: data.standings_link },
        { label: 'Problem set', url: data.problemset_link },
        { label: 'Editorial', url: data.editorial_link },
      ].filter((link) => link.url)

  return (
    <article>
      <title>{`${data.title} | The Grid`}</title>
      <header className="mb-4 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="mb-2">{data.title}</h1>
          <p className="mb-0 flex flex-wrap gap-2">
            <span className="status">{internal ? TYPES[data.internal_type] : 'External'}</span>
            {data.is_published === false && <span className="status">Draft</span>}
          </p>
        </div>
        {internal && data.is_published && !registered && (!me || isStudent) && (
          <div className="flex flex-wrap items-center gap-4">
            {blocked ? (
              <>
                <button type="button" className="primary" disabled>Register</button>
                <span className="text-muted">{blocked}</span>
              </>
            ) : (
              <Link className="primary" to={me ? registerPath : `/sign-in?next=${registerPath}`}>Register</Link>
            )}
          </div>
        )}
      </header>
      {(canManage || trainsIt) && (
        <nav className="mb-4 flex flex-wrap gap-4" aria-label="Manage this contest">
          {canManage && <Link className="button" to={`/manage/contests/${id}`}>{data.is_published === false ? 'Edit or publish' : 'Edit'}</Link>}
          {internal && <Link className="button" to={`/manage/contests/${id}/form`}>Questions</Link>}
          {internal && canManage && <Link className="button" to={`/manage/contests/${id}/registrations`}>Registrations</Link>}
          {internal && canManage && <Link className="button" to={`/manage/announcements/new?item_type=CONTEST&item_id=${id}`}>Email</Link>}
        </nav>
      )}
      <div className="max-w-[680px]">
        {registered === 'REGISTERED' && (
          <p>
            <strong>
              You are registered.
              {data.my_registration.payment_status === 'UNPAID' && " You haven't paid yet."}
              {data.my_registration.payment_status === 'PAID' && ' Your payment is received.'}
            </strong>{' '}
            <Link className="button" to="/me/registrations">My registrations</Link>
          </p>
        )}
        {registered === 'PAUSED' && <p><strong>Your registration is paused because of a ban.</strong></p>}
        <img src={data.cover_photo || '/images/default-contest.svg'} alt="" className="mb-4 max-h-80 w-full rounded-md object-cover" />
        <dl className={facts}>
          {internal ? (
            <>
              <dt className={term}>Starts</dt>
              <dd>{formatTime(data.start_time)}</dd>
              <dt className={term}>Ends</dt>
              <dd>{formatTime(data.end_time)}</dd>
              <dt className={term}>Register before</dt>
              <dd>{formatTime(data.registration_deadline)}</dd>
              <dt className={term}>Fee</dt>
              <dd>{data.fee_type === 'PAID' ? `${data.amount} BDT` : 'Free'}</dd>
              {data.payment_method && (
                <>
                  <dt className={term}>Payment</dt>
                  <dd>{METHODS[data.payment_method]}</dd>
                </>
              )}
              {data.offline_payment_date && (
                <>
                  <dt className={term}>Pay in person</dt>
                  <dd>{formatDate(data.offline_payment_date)}, {data.offline_payment_place}</dd>
                  <dt className={term}>Pay before</dt>
                  <dd>{formatTime(data.payment_deadline)}</dd>
                </>
              )}
              <dt className={term}>Registered</dt>
              <dd>{data.registration_count}</dd>
              {/* Only staff get this field from the server. */}
              {data.password && (
                <>
                  <dt className={term}>Password (staff only)</dt>
                  <dd className="wrap-anywhere">{data.password}</dd>
                </>
              )}
            </>
          ) : (
            <>
              <dt className={term}>Date</dt>
              <dd>{formatDate(data.contest_date)}</dd>
              <dt className={term}>Host</dt>
              <dd>{data.host_university}</dd>
            </>
          )}
          <dt className={term}>Links</dt>
          <dd className="flex flex-wrap gap-x-4">
            {links.map(({ label, url }) => <a key={label + url} href={url} target="_blank" rel="noreferrer">{label}</a>)}
          </dd>
        </dl>
        <Markdown>{withMentions(data.description)}</Markdown>
      </div>

      {internal && (
        <section className="mt-8">
          <h2>Standings</h2>
          {standings.length === 0 ? (
            <p>No standings yet.</p>
          ) : (
            <>
              <div className="mb-2 overflow-x-auto">
                <table>
                  <thead>
                    <tr><th>Rank</th><th>Name</th><th>Handle</th><th>Solved</th><th>Penalty</th></tr>
                  </thead>
                  <tbody>
                    {standings.map((row) => (
                      <tr key={row.student.id}>
                        <td>{row.rank}</td>
                        <td><Link to={`/users/${row.student.id}`}>{row.student.name}</Link></td>
                        <td>{row.handle}</td>
                        <td>{row.problems_solved}</td>
                        <td>{row.penalty}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="text-sm text-muted">Updated {formatTime(standings[0].synced_at)}</p>
            </>
          )}
        </section>
      )}
      <Link className="button" to="/contests">All contests</Link>
    </article>
  )
}
