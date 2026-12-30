# The Grid: Frontend pattern and pages

The rules every page of `the-grid-client` follows. Read this before writing or changing a page. The API is in [Endpoints.md](Endpoints.md) and the request and response fields are in [Schemas.md](Schemas.md).

## 1. The pattern

**Every page is self-contained.** One page is one component in one file, styled with Tailwind classes. Its state, requests, forms, tables and dialogs are all written inside it.

- **No reusable components.** The only shared ones are `Layout` and `Navbar`. No shared `Button`, `Card`, `Table`, `Modal` or `Pagination`.
- **A page never imports from another page.** If two pages need the same markup, write it in both.
- **Don't split a page** into smaller component files. If it gets too long to follow, it should probably be two pages.
- **One page may have several routes** when the screen is the same, such as "new" and "edit".

Three shared files are not pages or components, and nothing else may be added without a reason written here:

| File | Why it can't live in a page |
|---|---|
| `api.js` | Sends requests and refreshes the token. A refresh token works only once, so two pages refreshing separately would sign the user out. |
| `index.css` | All colors and basic styles (section 2). This is what keeps pages alike without shared components. |
| `App.jsx` | The list of routes |

```
the-grid-client/src/
  main.jsx
  App.jsx               routes only
  api.js
  index.css
  layout/
    Layout.jsx          navbar, page container, loads the signed-in user
    Navbar.jsx
  pages/
    public/             Contests.jsx, Contest.jsx, ...
    account/
    manage/
```

### Tools

React, Vite and plain JavaScript, plus:

- `tailwindcss` (version 4) for all styling
- `react-router` for the routes
- `react-markdown` for descriptions. It ignores raw HTML, which keeps them safe.

No UI library, state library or icon package. `index.css` is the only CSS file: there is no `.css` file per page and no `tailwind.config.js`.

`.env` holds `VITE_API_URL=http://localhost:8000` and `VITE_GOOGLE_CLIENT_ID=`, which must match the server's `GOOGLE_CLIENT_ID`.

### Inside a page

Always in this order, so every page reads the same way:

```jsx
import { useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router'
import { api } from '../../api'

export default function Seminars() {
  // 1. The signed-in user (null for a Visitor) and the state
  const { me } = useOutletContext()
  const [page, setPage] = useState(1)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  // 2. Loading
  useEffect(() => {
    let ignore = false // an older, slower answer must not replace a newer one
    api('GET', `/seminars?page=${page}`)
      .then((result) => { if (!ignore) { setData(result); setError('') } })
      .catch((e) => { if (!ignore) setError(e.message) })
    return () => { ignore = true }
  }, [page])

  // 3. Actions (submit, cancel, publish...)

  // 4. What to show: error, loading, empty, then the content
  if (error) return <p className="error" role="alert">{error}</p>
  if (!data) return <p>Loading...</p>
  return (
    <>
      <title>Seminars | The Grid</title>
      <header className="flex items-start justify-between gap-4">
        <h1>Seminars</h1>
      </header>
      {data.items.length === 0 && <p>No seminars yet.</p>}
      {/* ... */}
    </>
  )
}
```

### Rules for every page

- **Requests** go through `api(method, path, body)`. It returns the JSON, or throws an `Error` whose `message` can be shown to the user (`detail` from the server) and whose `status` is the HTTP code.
- **Four states:** loading, error, empty and content. None may be left out.
- **After an action,** use the row the server returns, or load again. Never assume it worked.
- **Permissions:** hide what the user can't do, using `me` (below). The server still checks everything, so a 403 is shown like any other error.
- **Filters and page numbers** go in the URL (`useSearchParams`) when someone may want to share or go back to them, as on Contests and Sessions.
- **Dates and times** are shown in the user's own time zone, such as `5 Jan 2027, 3:00 pm`. A form sends times with `new Date(value).toISOString()`.
- **Descriptions** are Markdown and shown with `react-markdown`. Never use `dangerouslySetInnerHTML`: the tokens are in `localStorage`, and a script in a description could steal them.
- **Mentions** are stored as `@[Ann Lee](12)`. Before showing the text, turn them into links: `text.replace(/@\[([^\]\n]+)\]\((\d+)\)/g, '[@$1](/users/$2)')`. When writing, typing `@` and 2 letters searches with `GET /mentions/search`.
- **Files** are uploaded with `POST /uploads` first. The returned `url` then goes in `cover_photo`, `picture`, `evidence` and so on.

### Sign-in

- `api.js` keeps both tokens in `localStorage`, adds the access token to each request, and on a 401 refreshes once with `POST /auth/refresh` and repeats the request. Only one refresh runs at a time, across tabs too (`navigator.locks`). If the refresh is refused, it removes the tokens and the user becomes a Visitor, so public pages keep working.
- `Layout` loads `GET /me` once and passes `{ me, reloadMe }` to every page through the router's `Outlet` context. Call `reloadMe()` after anything that changes the user, such as editing the profile.
- A page that needs sign-in sends a Visitor (`me` is `null`) to `/sign-in?next=<this page>`, and sign-in returns them there. `next` must start with a single `/`, so it can't lead to another website.

| Shorthand | True when |
|---|---|
| M/A | `me.roles` has an active MANAGER or ADVISOR |
| Scoped | `me.active_scopes` has this item |
| Student | `me.roles` has an active STUDENT. `me.is_banned` blocks taking part |
| Can announce | M/A, or `me.has_announcement_permission` |

## 2. Design

### Colors

Grey, light theme only. No gradients and no shadows. The only other colors are green and red, and only on yes and no buttons. These are the only colors. They are set in `@theme` in `index.css`, and Tailwind's own colors are switched off, so a class like `bg-blue-500` does nothing. Never write a color in a page, such as `bg-[#eee]`.

| Name | Value | Use |
|---|---|---|
| `page` | `#f5f5f5` | Page background |
| `surface` | `#ffffff` | Cards, tables, forms, navbar |
| `hover` | `#ebebeb` | Hovered row or link, selected filter |
| `line` | `#d9d9d9` | Lines and card borders |
| `control` | `#8c8c8c` | Borders of inputs and secondary buttons |
| `muted` | `#666666` | Secondary text: dates, labels, hints |
| `ink` | `#262626` | Text and headings |
| `primary` | `#333333` | Primary button, with white text |
| `primary-hover` | `#1a1a1a` | Primary button when hovered |
| `yes` | `#2e7d32` | Yes button, with white text |
| `yes-hover` | `#1b5e20` | Yes button when hovered |
| `no` | `#c62828` | No button, with white text |
| `no-hover` | `#8e1c1c` | No button when hovered |

Use them as Tailwind classes: `bg-surface`, `text-muted`, `border-line`.

Everything that isn't a yes or no button stays grey, so **words carry the meaning**. A status is a small grey bordered label that says "Paid", "Pending" or "Closed". An error is bold text with a dark left border, starting with what went wrong.

### What goes in `index.css`

Anything that must look the same on every page:

- the colors above and the font
- plain elements: `body`, headings, links, `button`, `input`, `select`, `textarea`, `label`, `table`, and the focus outline
- these classes, which any page can use: `primary`, `yes` and `no` for buttons, `button` for a link that looks like a plain button, `status` for the small label, `error` for an error message

A plain `<button>` is the secondary button, and `<button className="primary">` is the main one. Tailwind classes in a page are for arranging it (columns, spacing, sizes) and for its cards. They never restyle a button or an input.

When one page repeats a long list of classes, put it in a `const` at the top of that file.

### Layout and text

- The navbar is on top. The content is in one centered column, at most 1100px wide. Forms and long text are at most 680px.
- Spacing is always 4, 8, 16, 24 or 32px (`1`, `2`, `4`, `6` or `8` in Tailwind). Corners are 6px (`rounded-md`).
- Write the phone layout first, then add `sm:` or `lg:` for wider screens.
- The system font: 16px for text, 28px for the page title, 20px for sections, 14px for hints and table headers.
- Every page starts with its title on the left and the main action on the right.
- Use a table for data staff compare (registrations, users, logs) and simple bordered cards for things people browse (contests, seminars, sessions).
- On a phone, cards stack in one column, the navbar folds into a "Menu" button, and wide tables scroll sideways inside their own box.

### Buttons

| Kind | Look | Use |
|---|---|---|
| Primary | Dark grey, white text | The main action. **At most one per screen** |
| Yes | Green, white text | Agreeing: Approve, Accept, Mark as paid |
| No | Red, white text | Refusing or taking away: Reject, Decline, Remove, Ban, Force-end |
| Secondary | White, grey border | Everything else: Edit, Cancel, filters |
| Link as a button | Same as Secondary | Going to another page: Edit, Questions, "All contests". Use `<Link className="button">`, or `className="primary"` if it is the main action (Register) |
| Text link | Underlined | Only a name or a title, or words inside a sentence |

- **On a list or detail page:** the main action is at the top right, beside the title.
- **In a form:** under the last field, lined up with the left edge of the fields. The primary button is first, then Cancel.
- **In a table row:** in the last column, aligned right.
- **Page numbers:** Previous and Next centered under the list, with "Page 2 of 5" between them.
- **Yes and no together** (Approve and Reject, Accept and Decline): side by side, green first, then red.
- **Actions that are hard to undo** (ban, force-end, remove, publish, email everyone): the first button is secondary, away from the primary one. Clicking it shows a question in the same place with two buttons that say what they do. No browser `confirm()`.
- **The color follows what happens, not the word "yes".** "Yes, ban this Student" is red and "Yes, publish" is green. "Go back" is always a plain secondary button, because it changes nothing.
- **Labels are verbs:** "Create contest", "Mark as paid". Not "OK" or "Submit".
- **While sending,** the button is disabled and says "Saving...", so nothing is sent twice.
- **If an action exists but isn't possible now,** show it disabled with the reason beside it: "Registration closed on 4 Jan". If the user could never do it, hide it.
- At least 40px high, so it is easy to tap.

### Forms and accessibility

- One column. The label is above the field, the hint below it, and optional fields say "(optional)".
- Errors appear above the buttons. What the user typed is never lost.
- Real `<button>`, `<a>`, `<label>` and `<table>` elements. Everything works with the keyboard and shows a visible focus outline.
- Images have `alt` text. Each page sets its `<title>`.

### Navbar

- **Everyone:** The Grid (home), Announcements, Contests, Seminars, Sessions, Rankings, and "More" with Hall of Fame, Hall of Shame and History
- **Visitor:** Sign in
- **Signed in:** the bell with the unread count (`GET /me/notifications/unread-count`, on every page change), and a menu with the user's own pages and Sign out (`POST /auth/logout`)
- **Manage** appears for M/A, anyone with a scope, and Executives who can announce

## 3. Pages

43 pages. "Who" is who can open the page; the actions on it follow the Who column in Endpoints.md.

### Public (`pages/public/`)

| # | Page | Route | Shows and does | Endpoints |
|---|---|---|---|---|
| 1 | `Home` | `/` | A welcome, links to what the club offers, upcoming contests and seminars, latest announcements | `GET /announcements`, `GET /contests`, `GET /seminars` |
| 2 | `SignIn` | `/sign-in` | The Google button. An unknown email (404) goes on to Register with the Google token | `POST /auth/google` |
| 3 | `Register` | `/register` | Student sign-up form. The Google token comes from Sign in through the router's state. Opened without one, it goes to Sign in | `POST /auth/register` |
| 4 | `Announcements` | `/announcements` | List, newest first | `GET /announcements` |
| 5 | `Announcement` | `/announcements/:id` | One announcement | `GET /announcements/{id}` |
| 6 | `Contests` | `/contests` | List with filters: upcoming or finished, category, type. Staff also see drafts | `GET /contests` |
| 7 | `Contest` | `/contests/:id` | Details, my registration, standings. Main action: Register | `GET /contests/{id}`, `GET /contests/{id}/standings` |
| 8 | `Seminars` | `/seminars` | List: upcoming or past | `GET /seminars` |
| 9 | `Seminar` | `/seminars/:id` | Details, my registration. Main action: Register | `GET /seminars/{id}` |
| 10 | `Sessions` | `/sessions` | This semester's sessions, by level. Signed-in users can pick an older semester | `GET /sessions`, `GET /semesters/current`, `GET /semesters` |
| 11 | `Session` | `/sessions/:id` | Details, Trainers and, for members and staff, materials. Main action: Enroll | `GET /sessions/{id}`, `POST /sessions/{id}/enroll`, `GET /me/enrollments`, `GET /sessions/{id}/materials` |
| 12 | `Rankings` | `/rankings`, `/rankings/:year/:month` | The latest or a chosen month, with a month picker | `GET /rankings`, `GET /rankings/latest`, `GET /rankings/{year}/{month}` |
| 13 | `HallOfFame` | `/hall-of-fame` | People and their achievements | `GET /hall-of-fame` |
| 14 | `HallOfShame` | `/hall-of-shame` | Names and start dates of active bans | `GET /hall-of-shame` |
| 15 | `History` | `/history` | Club details, committee, past contests with photos | `GET /history` |
| 16 | `UserProfile` | `/users/:id` | Name, picture and Codeforces link. Mentions open this | `GET /users/{id}` |
| 17 | `NotFound` | any other | "Page not found" and a link home | |

### Account (`pages/account/`, signed in)

| # | Page | Route | Who | Shows and does | Endpoints |
|---|---|---|---|---|---|
| 18 | `EventRegistration` | `/contests/:id/register`, `/seminars/:id/register` | Student | The event's form. A missing judge handle links to My profile | `GET /{item}/{id}`, `GET /{item}/{id}/form`, `POST /{item}/{id}/registrations` |
| 19 | `MyProfile` | `/me` | Signed in | View and edit; the email can't change | `GET /me`, `PATCH /me`, `POST /uploads` |
| 20 | `MyRegistrations` | `/me/registrations` | Student | Status and payment. Pay online, or cancel | `GET /me/registrations`, `GET /{item}/{id}` for each title, `POST /registrations/{id}/pay`, `POST /registrations/{id}/cancel` |
| 21 | `PaymentResult` | `/payments/success`, `/payments/fail`, `/payments/cancel` | Student | Where SSLCommerz sends the user back. The address proves nothing, so it says the payment is being confirmed and links to My registrations | |
| 22 | `MyEnrollments` | `/me/enrollments` | Student | My sessions and their status | `GET /me/enrollments` |
| 23 | `Notifications` | `/me/notifications` | Signed in | List; opening one marks it read and goes to its item. Mark all as read | `GET /me/notifications`, `POST /me/notifications/read`, `POST /me/notifications/read-all` |
| 24 | `MyInvitations` | `/me/trainer-invitations` | Signed in | Accept or decline a Trainer invitation | `GET /me/trainer-invitations`, `POST /trainer-invitations/{id}/respond` |
| 25 | `MyBans` | `/me/bans` | Student | My bans with the reason and the end date | `GET /me/bans` |
| 26 | `AiCoach` | `/me/ai` | Student | Ask for insights or topics, requests left today, past answers | `POST /me/ai-requests`, `GET /me/ai-requests`, `GET /me/ai-quota` |

### Manage (`pages/manage/`)

| # | Page | Route | Who | Shows and does | Endpoints |
|---|---|---|---|---|---|
| 27 | `Manage` | `/manage` | Anyone with a panel | Links to the pages this user may open, and the items they are scoped to | `GET /me`, `GET /{item}/{id}` for each name |
| 28 | `ContestForm` | `/manage/contests/new`, `/manage/contests/:id` | M/A, scoped; Trainers for their own session's contests | Create or edit a contest, publish it, extend the payment deadline | `POST /contests`, `GET /sessions`, `GET /contests/{id}`, `PATCH /contests/{id}`, `POST /contests/{id}/publish`, `POST /contests/{id}/payment-deadline`, `POST /uploads` |
| 29 | `SeminarForm` | `/manage/seminars/new`, `/manage/seminars/:id` | M/A, scoped | Create, edit or publish a seminar | `POST /seminars`, `GET /seminars/{id}`, `GET /seminars/{id}/form`, `PATCH /seminars/{id}`, `POST /seminars/{id}/publish`, `POST /uploads` |
| 30 | `FormBuilder` | `/manage/contests/:id/form`, `/manage/seminars/:id/form` | M/A, scoped; Trainers for their own session's contests | The questions of the registration form. Read-only once published | `GET /{item}/{id}/form`, `PUT /{item}/{id}/form` |
| 31 | `EventRegistrations` | `/manage/contests/:id/registrations`, `/manage/seminars/:id/registrations` | M/A, scoped | Search by Student ID, read answers, mark as paid, undo a payment | `GET /{item}/{id}`, `GET /{item}/{id}/registrations`, `POST /registrations/{id}/payments/offline`, `POST /payments/{id}/undo` |
| 32 | `SessionForm` | `/manage/sessions/new`, `/manage/sessions/:id` | M/A, scoped | Create, edit or force-end a session | `POST /sessions`, `GET /sessions/{id}`, `PATCH /sessions/{id}`, `POST /sessions/{id}/close`, `POST /uploads` |
| 33 | `SessionMembers` | `/manage/sessions/:id/members` | M/A, scoped, external Trainers | Members, and approve or reject | `GET /sessions/{id}/enrollments`, `POST /enrollments/{id}/decide` |
| 34 | `SessionMaterials` | `/manage/sessions/:id/materials` | M/A, scoped | Add, edit or delete materials | `GET /sessions/{id}/materials`, `POST /sessions/{id}/materials`, `PATCH /materials/{id}`, `DELETE /materials/{id}`, `POST /uploads` |
| 35 | `Semesters` | `/manage/semesters` | M/A | Create a semester, change the end date, go back to an old one | `GET /semesters`, `POST /semesters`, `PATCH /semesters/{id}`, `POST /semesters/{id}/set-current` |
| 36 | `AnnouncementForm` | `/manage/announcements/new` | Can announce, scoped | Write one of the three kinds. With `?item_type=&item_id=` it is an email about that item | `POST /announcements`, `GET /{item}/{id}`, `POST /uploads` |
| 37 | `Emails` | `/manage/emails`, `/manage/emails/:id` | M/A | The email log, and one email with its text | `GET /emails`, `GET /emails/{id}` |
| 38 | `People` | `/manage/people` | M/A | Search users. Roles and their history. Only Advisors can change the Manager, Executives and Advisors | `GET /users`, `GET /user-roles`, `POST /managers`, `POST /executives`, `POST /advisors`, `POST /advisors/new`, `POST /advisors/leave`, `POST /user-roles/{id}/remove` |
| 39 | `Trainers` | `/manage/trainers` | M/A | Invite Trainers and follow the invitations | `POST /trainer-invitations`, `GET /trainer-invitations`, `GET /users` |
| 40 | `Scopes` | `/manage/scopes` | M/A | Give Executives and Trainers their items, and Executives the announcement permission | `POST /scopes`, `GET /scopes`, `GET /{item}/{id}` for each name, `POST /scopes/{id}/remove`, `POST /announcement-permissions`, `GET /announcement-permissions`, `POST /announcement-permissions/{id}/revoke`, `GET /users`, `GET /contests`, `GET /seminars`, `GET /sessions` |
| 41 | `Bans` | `/manage/bans` | M/A | Ban a Student, lift a ban, full history | `GET /bans`, `POST /bans`, `POST /bans/{id}/lift`, `GET /users`, `POST /uploads` |
| 42 | `ClubPages` | `/manage/club` | M/A | Edit the Hall of Fame, the history entries and the club details | `GET /hall-of-fame`, `POST /hall-of-fame`, `PATCH /hall-of-fame/{id}`, `GET /history`, `POST /history-entries`, `PATCH /history-entries/{id}`, `PUT /club-info`, `GET /contests`, `GET /contests/{id}`, `GET /users`, `POST /uploads` |
| 43 | `AuditLog` | `/manage/audit-log` | M/A | Every change, with filters | `GET /audit-logs` |

The Contest, Seminar and Session pages (7, 9 and 11) show staff the links to that item's manage pages, and Announcements (4) shows "New announcement" to those who can announce.

Every page where a description is written also uses `GET /mentions/search`.

Endpoints without a page: `GET /bans/{id}` (the lists already have every detail), `GET /health`, and the four `/payments/sslcommerz/...` addresses, which only SSLCommerz calls.

## 4. Build order

Each step can be used and checked before the next one starts.

1. **Base:** `index.css`, `api.js`, `Layout`, `Navbar`, `App.jsx`, `NotFound`. Remove the Vite starter files.
2. **Sign-in:** pages 2, 3 and 19, and Home (1)
3. **Public pages:** 4 to 16
4. **Student pages:** 18, 20 to 26
5. **Managing events:** 27 to 34
6. **Managing the club:** 35 to 43

A page is done when it handles all four states, works at phone width and with the keyboard, was tried against the running server as each role that can open it, and `npm run lint` and `npm run build` pass.
