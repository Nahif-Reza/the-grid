import { useEffect, useState } from 'react'
import Markdown from 'react-markdown'
import { Link } from 'react-router'
import { api } from '../../api'

// @[Ann Lee](12) becomes a link to that person
function withMentions(text) {
  return text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')
}

export default function HallOfFame() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api('GET', '/hall-of-fame')
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  return (
    <>
      <title>Hall of Fame | The Grid</title>
      <h1>Hall of Fame</h1>
      {data.length === 0 && <p>Nobody has been added yet.</p>}
      <div className="grid items-start gap-4 lg:grid-cols-2">
        {data.map((person) => (
          <article key={person.id} className="flex min-w-0 flex-wrap gap-4 rounded-md border border-line bg-surface p-4 sm:flex-nowrap">
            <img
              src={person.picture}
              alt={person.name}
              referrerPolicy="no-referrer"
              className="size-24 shrink-0 rounded-md border border-line object-cover"
            />
            <div className="min-w-0">
              <h2 className="mb-1">
                {person.user_id ? <Link to={`/users/${person.user_id}`}>{person.name}</Link> : person.name}
              </h2>
              <p><a className="button" href={person.codeforces_profile} target="_blank" rel="noreferrer">Codeforces profile</a></p>
              <Markdown>{withMentions(person.description)}</Markdown>
            </div>
          </article>
        ))}
      </div>
    </>
  )
}
