import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { api } from '../../api'

const CATEGORIES = { TOP_SOLVER: 'Top solvers', TOP_CONTESTANT: 'Top contestants' }
const SUBCATEGORIES = { FRESHER: 'Freshers', FEMALE: 'Female', GENERAL: 'General' }

export default function Rankings() {
  const { year, month } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let ignore = false
    async function load() {
      const months = (await api('GET', '/rankings?size=100')).items
      if (months.length === 0 && !year) return { months, ranking: null }
      return { months, ranking: await api('GET', year ? `/rankings/${year}/${month}` : '/rankings/latest') }
    }
    load()
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [year, month])

  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  const { months, ranking } = data
  return (
    <>
      <title>Rankings | The Grid</title>
      <h1>Rankings</h1>
      {!ranking && <p>No rankings yet. A new one is published every month.</p>}
      {ranking && (
        <>
          <div className="mb-8 max-w-[300px]">
            <label htmlFor="month">Month</label>
            <select id="month" value={`${ranking.year}/${ranking.month}`} onChange={(e) => navigate(`/rankings/${e.target.value}`)}>
              {months.map((m) => <option key={m.id} value={`${m.year}/${m.month}`}>{m.name}</option>)}
            </select>
          </div>
          {Object.entries(CATEGORIES).map(([category, categoryName]) => (
            <section key={category} className="mb-8">
              <h2>{categoryName}</h2>
              <div className="grid items-start gap-4 lg:grid-cols-3">
                {Object.entries(SUBCATEGORIES).map(([subcategory, name]) => {
                  const entries = ranking.entries.filter((e) => e.category === category && e.subcategory === subcategory)
                  return (
                    <div key={subcategory} className="min-w-0">
                      <h3 className="mb-2">{name}</h3>
                      {entries.length === 0 ? (
                        <p className="text-muted">Nobody this month.</p>
                      ) : (
                        <div className="overflow-x-auto">
                          <table>
                            <thead><tr><th>#</th><th>Name</th><th className="text-right">Score</th></tr></thead>
                            <tbody>
                              {entries.map((e) => (
                                <tr key={e.position}>
                                  <td>{e.position}</td>
                                  <td><Link to={`/users/${e.student.id}`}>{e.student.name}</Link></td>
                                  <td className="text-right">{Number(e.score)}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
            </section>
          ))}
        </>
      )}
    </>
  )
}
