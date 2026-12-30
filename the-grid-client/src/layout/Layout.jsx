import { useCallback, useEffect, useState } from 'react'
import { Outlet } from 'react-router'
import { api, hasTokens } from '../api'
import Navbar from './Navbar'

export default function Layout() {
  // undefined while loading, null for a Visitor
  const [me, setMe] = useState(hasTokens() ? undefined : null)
  const [error, setError] = useState('')

  const reloadMe = useCallback(
    () =>
      (hasTokens() ? api('GET', '/me') : Promise.resolve(null))
        .then((user) => {
          setMe(user)
          setError('')
        })
        .catch((e) => {
          if (e.status === 401) setMe(null)
          else setError(e.message)
        }),
    [],
  )

  useEffect(() => {
    reloadMe()
    const onSignedOut = () => setMe(null)
    window.addEventListener('signed-out', onSignedOut)
    return () => window.removeEventListener('signed-out', onSignedOut)
  }, [reloadMe])

  let content = <Outlet context={{ me, reloadMe }} />
  if (me === undefined) {
    content = error ? (
      <>
        <p className="error" role="alert">{error}</p>
        <button type="button" onClick={reloadMe}>Try again</button>
      </>
    ) : (
      <p>Loading...</p>
    )
  }

  return (
    <>
      <Navbar me={me} />
      <main className="mx-auto max-w-[1100px] px-4 py-8">{content}</main>
    </>
  )
}
