const API_URL = import.meta.env.VITE_API_URL

export function hasTokens() {
  return localStorage.getItem('access_token') !== null
}

export function saveTokens({ access_token, refresh_token }) {
  localStorage.setItem('access_token', access_token)
  localStorage.setItem('refresh_token', refresh_token)
}

function clearTokens() {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  window.dispatchEvent(new Event('signed-out'))
}

/** Send a request and return its JSON. Throws an Error with a `message` to show and the HTTP `status`. */
export async function api(method, path, body) {
  const token = localStorage.getItem('access_token')
  let response = await send(method, path, body, token)
  if (response.status === 401 && token) {
    await refresh(token)
    // Without a token now, if the refresh was refused: public pages must still work.
    response = await send(method, path, body, localStorage.getItem('access_token'))
  }
  if (!response.ok) throw await toError(response)
  return response.status === 204 ? null : response.json()
}

export async function signOut() {
  const refresh_token = localStorage.getItem('refresh_token')
  clearTokens()
  if (refresh_token) await send('POST', '/auth/logout', { refresh_token })
}

async function send(method, path, body, token) {
  const headers = {}
  if (token) headers.Authorization = `Bearer ${token}`
  if (body && !(body instanceof FormData)) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(body)
  }
  try {
    return await fetch(API_URL + path, { method, headers, body })
  } catch {
    throw new Error("Can't reach the server. Check your connection and try again.")
  }
}

// A refresh token works only once, so only one request in one tab may use it.
function refresh(oldToken) {
  return navigator.locks.request('refresh-token', async () => {
    if (localStorage.getItem('access_token') !== oldToken) return // someone else just did it
    const refresh_token = localStorage.getItem('refresh_token')
    const response = await send('POST', '/auth/refresh', { refresh_token })
    if (response.ok) {
      const tokens = await response.json()
      // Not if the user signed out while waiting
      if (localStorage.getItem('refresh_token') === refresh_token) saveTokens(tokens)
      return
    }
    if (response.status >= 500) throw await toError(response)
    // Another tab's new tokens can take a moment to appear in this tab. If they do, that tab
    // used the refresh token first, and the user is still signed in.
    await new Promise((resolve) => setTimeout(resolve, 500))
    if (localStorage.getItem('access_token') === oldToken) clearTokens()
  })
}

async function toError(response) {
  let message = `Something went wrong (${response.status}). Try again.`
  try {
    const { detail } = await response.json()
    if (typeof detail === 'string') message = detail
    // A 422 lists every invalid field: { loc: ['body', 'title'], msg: 'Field required' }
    else if (Array.isArray(detail)) {
      message = detail
        .map(({ loc, msg }) => [loc.slice(1).join(' '), msg].filter(Boolean).join(': '))
        .join('. ')
    }
  } catch {
    // The body wasn't JSON, so keep the general message.
  }
  return Object.assign(new Error(message), { status: response.status })
}
