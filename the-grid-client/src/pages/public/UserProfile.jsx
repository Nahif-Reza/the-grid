import { useEffect, useState } from 'react'
import { useParams } from 'react-router'
import { api } from '../../api'

export default function UserProfile() {
  const { id } = useParams()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api('GET', `/users/${id}`)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [id])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  const handle = data.codeforces_handle
  return (
    <div className="flex flex-wrap items-center gap-4">
      <title>{`${data.name} | The Grid`}</title>
      <img
        src={data.profile_picture}
        alt=""
        referrerPolicy="no-referrer"
        className="size-24 shrink-0 rounded-md border border-line object-cover"
      />
      <div className="min-w-0">
        <h1 className="mb-1">{data.name}</h1>
        {handle ? (
          <p className="mb-0">
            Codeforces: <a href={`https://codeforces.com/profile/${encodeURIComponent(handle)}`} target="_blank" rel="noreferrer">{handle}</a>
          </p>
        ) : (
          <p className="mb-0 text-muted">No Codeforces handle added.</p>
        )}
      </div>
    </div>
  )
}
