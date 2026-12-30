import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Link, Navigate, useOutletContext, useSearchParams } from 'react-router'
import { api } from '../../api'

const TYPES = { INSIGHTS: 'My strengths and weaknesses', TOPIC_SUGGESTION: 'What to learn next' }
const card = 'mb-4 rounded-md border border-line bg-surface p-4'
const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

export default function AiCoach() {
  const { me } = useOutletContext()
  const signedIn = Boolean(me)
  const [params, setParams] = useSearchParams()
  const page = Number(params.get('page')) || 1
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [version, setVersion] = useState(0) // changing it loads everything again
  const [sending, setSending] = useState(false)
  const [sendError, setSendError] = useState('')

  useEffect(() => {
    if (!signedIn) return
    let ignore = false
    Promise.all([api('GET', '/me/ai-quota'), api('GET', `/me/ai-requests?page=${page}&size=5`)])
      .then(([quota, answers]) => { if (!ignore) { setData({ quota, answers }); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [page, signedIn, version])

  async function handleSubmit(e) {
    e.preventDefault()
    const type = e.currentTarget.elements.type.value
    setSending(true)
    setSendError('')
    try {
      await api('POST', '/me/ai-requests', { type })
      setParams({}) // the new answer is on the first page
      setVersion((v) => v + 1)
    } catch (err) {
      setSendError(err.message)
    }
    setSending(false)
  }

  if (!me) return <Navigate to="/sign-in?next=/me/ai" replace />
  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>

  const { quota, answers } = data
  const pages = Math.ceil(answers.total / answers.size)
  const left = Math.max(0, quota.limit - quota.used_today)
  let blocked = ''
  if (me.is_banned) blocked = "You can't use the AI coach while you are banned."
  else if (!me.student_profile?.codeforces_handle) blocked = <><Link to="/me">Add your Codeforces handle</Link> first.</>
  else if (left === 0) blocked = `You can ask again after ${formatTime(quota.resets_at)}.`

  return (
    <div className="max-w-[680px]">
      <title>AI coach | The Grid</title>
      <h1>AI coach</h1>
      <p>
        The coach looks at the last problems you solved on Codeforces. Only the problems are sent to the AI, not your name or
        handle. It can be wrong, so check its advice.
      </p>

      <form className="mb-8 grid gap-4" onSubmit={handleSubmit}>
        <div>
          <label htmlFor="type">Ask about</label>
          <select id="type" name="type">
            {Object.entries(TYPES).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <p className="mt-1 mb-0 text-sm text-muted">{left} of {quota.limit} questions left today</p>
        </div>
        {sendError && <p className="error mb-0" role="alert">{sendError}</p>}
        <div className="flex flex-wrap items-center gap-4">
          <button className="primary" disabled={sending || Boolean(blocked)}>{sending ? 'Thinking...' : 'Ask the coach'}</button>
          <span role="status" className="text-muted empty:hidden">{sending ? 'This can take up to a minute.' : blocked}</span>
        </div>
      </form>

      <h2>Answers</h2>
      {answers.items.length === 0 && <p>No answers yet.</p>}
      {answers.items.map((a) => (
        <article key={a.id} className={card}>
          <h3 className="mb-1">{TYPES[a.type]}</h3>
          <p className="text-sm text-muted">{formatTime(a.requested_at)}</p>
          <Markdown>{a.result}</Markdown>
        </article>
      ))}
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
