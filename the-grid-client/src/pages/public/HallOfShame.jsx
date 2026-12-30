import { useEffect, useState } from 'react'
import { api } from '../../api'

const day = { day: 'numeric', month: 'short', year: 'numeric' }

// A date without a time is read as UTC, so it must be shown as UTC to stay the same day.
function formatDate(value) {
  return new Date(value).toLocaleDateString('en-GB', { ...day, timeZone: 'UTC' })
}

export default function HallOfShame() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    api('GET', '/hall-of-shame')
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  return (
    <div className="max-w-[680px]">
      <title>Hall of Shame | The Grid</title>
      <h1>Hall of Shame</h1>
      {data.length === 0 ? (
        <p>Nobody is banned.</p>
      ) : (
        <>
          <p>Students who are banned now.</p>
          <div className="overflow-x-auto">
            <table>
              <thead><tr><th>Name</th><th>Banned since</th></tr></thead>
              <tbody>
                {data.map((ban) => (
                  <tr key={ban.id}><td>{ban.student_name}</td><td>{formatDate(ban.start_date)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
