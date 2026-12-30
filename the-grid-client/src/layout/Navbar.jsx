import { useEffect, useState } from 'react'
import { Link, NavLink, useLocation, useNavigate } from 'react-router'
import { api, signOut } from '../api'

const item =
  'flex min-h-10 cursor-pointer items-center rounded-md p-2 whitespace-nowrap no-underline hover:bg-hover hover:text-ink ' +
  'aria-[current=page]:font-semibold aria-[current=page]:underline aria-[current=page]:underline-offset-8'
const summary =
  `${item} list-none [&::-webkit-details-marker]:hidden after:mr-1 after:mb-1 after:ml-2 after:size-1.5 ` +
  'after:rotate-45 after:border-r-2 after:border-b-2'
const menu =
  'pl-4 lg:absolute lg:top-full lg:z-10 lg:mt-1 lg:min-w-50 lg:rounded-md lg:border lg:border-line lg:bg-surface lg:p-2'

export default function Navbar({ me }) {
  const { pathname } = useLocation()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false) // the menu on a phone
  const [unread, setUnread] = useState(0)

  useEffect(() => {
    if (!me) return
    let ignore = false
    api('GET', '/me/notifications/unread-count')
      .then(({ count }) => { if (!ignore) setUnread(count) })
      .catch(() => {}) // the badge isn't worth an error message
    return () => { ignore = true }
  }, [me, pathname])

  const roles = me ? me.roles.map((r) => r.role) : []
  const canManage =
    roles.includes('MANAGER') ||
    roles.includes('ADVISOR') ||
    me?.has_announcement_permission ||
    me?.active_scopes.length > 0

  function handleSignOut() {
    signOut().catch(() => {}) // already signed out here, even if the server can't be reached
    navigate('/')
  }

  function closeMenus(e) {
    if (!e.target.closest('a')) return
    setOpen(false)
    for (const details of e.currentTarget.querySelectorAll('details')) details.open = false
  }

  function closeOnLeave(e) {
    if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.open = false
  }

  return (
    <header className="border-b border-line bg-surface">
      <nav className="mx-auto flex min-h-14 max-w-[1100px] flex-wrap items-center gap-4 px-4 py-2 lg:flex-nowrap" aria-label="Main">
        <Link to="/" className="text-xl font-bold whitespace-nowrap no-underline">The Grid</Link>
        <button
          type="button"
          className="ml-auto lg:hidden"
          aria-expanded={open}
          aria-controls="navbar-links"
          onClick={() => setOpen(!open)}
        >
          Menu
        </button>

        <div
          id="navbar-links"
          className={`${open ? 'block' : 'hidden'} basis-full lg:flex lg:flex-1 lg:items-center lg:gap-1`}
          onClick={closeMenus}
        >
          <NavLink className={item} to="/announcements">Announcements</NavLink>
          <NavLink className={item} to="/contests">Contests</NavLink>
          <NavLink className={item} to="/seminars">Seminars</NavLink>
          <NavLink className={item} to="/sessions">Sessions</NavLink>
          <NavLink className={item} to="/rankings">Rankings</NavLink>
          <details className="relative" onBlur={closeOnLeave}>
            <summary className={summary}>More</summary>
            <div className={menu}>
              <NavLink className={item} to="/hall-of-fame">Hall of Fame</NavLink>
              <NavLink className={item} to="/hall-of-shame">Hall of Shame</NavLink>
              <NavLink className={item} to="/history">History</NavLink>
            </div>
          </details>

          <div className="mt-2 border-t border-line pt-2 lg:mt-0 lg:ml-auto lg:flex lg:items-center lg:gap-1 lg:border-0 lg:pt-0">
            {me === null && <NavLink className={item} to="/sign-in">Sign in</NavLink>}
            {me && (
              <>
                {canManage && <NavLink className={item} to="/manage">Manage</NavLink>}
                <NavLink
                  className={item}
                  to="/me/notifications"
                  aria-label={unread ? `Notifications, ${unread} unread` : 'Notifications'}
                >
                  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
                    <path d="M13.7 21a2 2 0 0 1-3.4 0" />
                  </svg>
                  {unread > 0 && <span className="ml-1 min-w-5 rounded-md bg-primary px-1 text-center text-sm text-surface">{unread > 99 ? '99+' : unread}</span>}
                </NavLink>
                <details className="relative" onBlur={closeOnLeave}>
                  <summary className={summary}><span className="truncate lg:max-w-35">{me.name}</span></summary>
                  <div className={`${menu} lg:right-0`}>
                    <NavLink className={item} to="/me" end>My profile</NavLink>
                    {roles.includes('STUDENT') && (
                      <>
                        <NavLink className={item} to="/me/registrations">My registrations</NavLink>
                        <NavLink className={item} to="/me/enrollments">My sessions</NavLink>
                        <NavLink className={item} to="/me/ai">AI coach</NavLink>
                        <NavLink className={item} to="/me/bans">My bans</NavLink>
                      </>
                    )}
                    <NavLink className={item} to="/me/trainer-invitations">Trainer invitations</NavLink>
                    <button type="button" className="mt-2 w-full" onClick={handleSignOut}>Sign out</button>
                  </div>
                </details>
              </>
            )}
          </div>
        </div>
      </nav>
    </header>
  )
}
