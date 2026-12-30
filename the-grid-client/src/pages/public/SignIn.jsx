import { useEffect, useRef, useState } from 'react'
import { Navigate, useNavigate, useOutletContext, useSearchParams } from 'react-router'
import { api, saveTokens } from '../../api'

const CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID

export default function SignIn() {
  const { me, reloadMe } = useOutletContext()
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const googleButton = useRef(null)
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(CLIENT_ID ? '' : "Google sign-in isn't set up: VITE_GOOGLE_CLIENT_ID is empty.")

  // Only a path on this site: "//other.com" would lead to another website.
  const wanted = params.get('next') ?? ''
  const next = /^\/(?![/\\])[^\\\s]*$/.test(wanted) ? wanted : '/'

  useEffect(() => {
    if (!CLIENT_ID) return
    let ignore = false

    async function signIn({ credential }) {
      setSending(true)
      setError('')
      try {
        saveTokens(await api('POST', '/auth/google', { id_token: credential }))
        await reloadMe() // `me` is set now, so the page goes to `next`
        setError("You are signed in, but your account couldn't be loaded. Reload the page.")
      } catch (e) {
        if (e.status === 404) navigate('/register', { state: { idToken: credential, next } })
        else setError(e.message)
      }
      setSending(false)
    }

    const script = document.createElement('script')
    script.src = 'https://accounts.google.com/gsi/client?hl=en'
    script.onload = () => {
      if (ignore) return
      const { id } = window.google.accounts
      id.initialize({ client_id: CLIENT_ID, callback: signIn })
      id.renderButton(googleButton.current, { theme: 'outline', size: 'large', text: 'continue_with', locale: 'en' })
    }
    script.onerror = () => {
      if (!ignore) setError("Can't load Google sign-in. Check your connection or ad blocker, then reload the page.")
    }
    document.head.append(script)
    return () => {
      ignore = true
      script.remove()
    }
  }, [navigate, next, reloadMe])

  if (me) return <Navigate to={next} replace />
  return (
    <div className="max-w-[680px]">
      <title>Sign in | The Grid</title>
      <h1>Sign in</h1>
      <p>Use your Google account. If you are new here, you will fill in a short form next.</p>
      {error && <p className="error" role="alert">{error}</p>}
      <div ref={googleButton} className="min-h-10 max-w-[300px]" />
      {sending && <p className="mt-4" role="status">Signing in...</p>}
    </div>
  )
}
