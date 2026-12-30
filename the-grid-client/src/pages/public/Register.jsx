import { useState } from 'react'
import { Link, Navigate, useLocation, useOutletContext } from 'react-router'
import { api, saveTokens } from '../../api'

const hint = 'mt-1 mb-0 text-sm text-muted'

// Only to show the account and fill in the name. The server checks the token itself.
function readToken(token) {
  const base64 = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
  const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0))
  return JSON.parse(new TextDecoder().decode(bytes))
}

export default function Register() {
  const { me, reloadMe } = useOutletContext()
  const { state } = useLocation() // { idToken, next } from SignIn
  const [sending, setSending] = useState(false)
  const [error, setError] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    const form = Object.fromEntries(new FormData(e.currentTarget))
    setSending(true)
    setError(null)
    try {
      saveTokens(
        await api('POST', '/auth/register', {
          id_token: state.idToken,
          name: form.name,
          gender: form.gender,
          student_id: form.student_id.trim(),
          phone_number: form.phone_number.trim() || null,
          codeforces_handle: form.codeforces_handle.trim() || null,
          vjudge_handle: form.vjudge_handle.trim() || null,
        }),
      )
      await reloadMe() // `me` is set now, so the page goes to `next`
      setError({ message: "Your account was created, but it couldn't be loaded. Reload the page." })
    } catch (err) {
      setError(err)
    }
    setSending(false)
  }

  if (me) return <Navigate to={state?.next ?? '/'} replace />
  if (!state?.idToken) return <Navigate to="/sign-in" replace />
  const google = readToken(state.idToken)
  return (
    <div className="max-w-[680px]">
      <title>Register | The Grid</title>
      <h1>Create your account</h1>
      <p>
        For Students. You are registering as <strong>{google.email}</strong>, and this email can't be changed later.{' '}
        <Link className="button" to="/sign-in">Use another account</Link>
      </p>

      <form className="grid gap-4" onSubmit={handleSubmit}>
        <div>
          <label htmlFor="name">Name</label>
          <input id="name" name="name" defaultValue={google.name} autoComplete="name" maxLength={100} required />
        </div>
        <div>
          <label htmlFor="gender">Gender</label>
          <select id="gender" name="gender" defaultValue="" required>
            <option value="" disabled>Choose</option>
            <option value="FEMALE">Female</option>
            <option value="MALE">Male</option>
          </select>
        </div>
        <div>
          <label htmlFor="student_id">Student ID</label>
          <input
            id="student_id"
            name="student_id"
            inputMode="numeric"
            pattern="\s*\d{2}[1-3]\d*\s*"
            title="Digits only, and the third digit is 1, 2 or 3"
            aria-describedby="student_id_hint"
            required
          />
          <p id="student_id_hint" className={hint}>Digits only. It can't be changed later.</p>
        </div>
        <div>
          <label htmlFor="phone_number">Phone number (optional)</label>
          <input id="phone_number" name="phone_number" type="tel" autoComplete="tel" maxLength={20} />
        </div>
        <div>
          <label htmlFor="codeforces_handle">Codeforces handle (optional)</label>
          <input id="codeforces_handle" name="codeforces_handle" maxLength={100} aria-describedby="handle_hint" />
        </div>
        <div>
          <label htmlFor="vjudge_handle">Vjudge handle (optional)</label>
          <input id="vjudge_handle" name="vjudge_handle" maxLength={100} aria-describedby="handle_hint" />
          <p id="handle_hint" className={hint}>You need the handle of a contest's judge to register for it. You can add these later.</p>
        </div>

        {error && (
          <p className="error mb-0" role="alert">
            {error.message} {error.status === 401 && <Link className="button" to="/sign-in">Sign in with Google again</Link>}
          </p>
        )}
        <div>
          <button className="primary" disabled={sending}>{sending ? 'Creating...' : 'Create account'}</button>
        </div>
      </form>
    </div>
  )
}
