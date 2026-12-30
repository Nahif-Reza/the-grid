import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Link, useParams } from 'react-router'
import { api } from '../../api'

const day = { day: 'numeric', month: 'short', year: 'numeric' }

function formatTime(value) {
  return new Date(value).toLocaleString('en-GB', { ...day, hour: 'numeric', minute: '2-digit', hour12: true })
}

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
}

export default function Announcement() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api('GET', `/announcements/${id}`)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [id])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  return (
    <article className="max-w-[680px]">
      <title>{`${data.title} | The Grid`}</title>
      <h1 className="mb-1">{data.title}</h1>
      <p className="text-sm text-muted">{formatTime(data.created_at)}, by {data.created_by.name}</p>
      <img src={data.cover_photo || '/images/default-announcement.svg'} alt="" className="mb-4 max-h-80 w-full rounded-md object-cover" />
      <Markdown>{withMentions(data.description)}</Markdown>
      <Link className="button" to="/announcements">All announcements</Link>
    </article>
  )
}
