import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Link } from 'react-router'
import { api } from '../../api'

const ROLES = { ADVISOR: 'Advisor', MANAGER: 'Manager', EXECUTIVE: 'Executive' }

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
}

export default function History() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api('GET', '/history')
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  return (
    <>
      <title>History | The Grid</title>
      <h1>History</h1>

      <section className="mb-8 max-w-[680px]">
        <h2>About the club</h2>
        {data.club_info ? <Markdown>{withMentions(data.club_info.description)}</Markdown> : <p>Nothing has been written yet.</p>}
      </section>

      <section className="mb-8">
        <h2>Committee</h2>
        {data.committee.length === 0 && <p>No committee members yet.</p>}
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.committee.map(({ user, role, email, phone_number, room_number }) => (
            <article key={`${role}-${user.id}`} className="flex gap-4 rounded-md border border-line bg-surface p-4">
              <img
                src={user.profile_picture}
                alt=""
                referrerPolicy="no-referrer"
                className="size-16 shrink-0 rounded-md border border-line object-cover"
              />
              <div className="min-w-0 text-sm wrap-anywhere text-muted">
                <h3 className="mb-0 text-base text-ink"><Link to={`/users/${user.id}`}>{user.name}</Link></h3>
                <div>{ROLES[role]}</div>
                <a href={`mailto:${email}`}>{email}</a>
                {phone_number && <div>{phone_number}</div>}
                {room_number && <div>Room {room_number}</div>}
              </div>
            </article>
          ))}
        </div>
      </section>

      <section>
        <h2>Past contests</h2>
        {data.entries.length === 0 && <p>No past contests yet.</p>}
        {data.entries.map((entry) => (
          <article key={entry.id} className="mb-4 rounded-md border border-line bg-surface p-4">
            <div className="max-w-[680px]">
              <h3 className="mb-1 text-xl">{entry.title}</h3>
              <p className="flex gap-2"><span className="status">{entry.entry_type}</span><span className="status">{entry.year}</span></p>
              {entry.cover_photo && <img src={entry.cover_photo} alt="" className="mb-4 max-h-80 w-full rounded-md object-cover" />}
              {entry.results && <p className="whitespace-pre-line"><strong>Results:</strong> {entry.results}</p>}
              <Markdown>{withMentions(entry.description)}</Markdown>
            </div>
            {entry.images.length > 0 && (
              <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
                {entry.images.map(({ id, image }, i) => (
                  <a key={id} href={image} target="_blank" rel="noreferrer">
                    <img src={image} alt={`${entry.title}, photo ${i + 1}`} loading="lazy" className="aspect-video w-full rounded-md object-cover" />
                  </a>
                ))}
              </div>
            )}
          </article>
        ))}
      </section>
    </>
  )
}
