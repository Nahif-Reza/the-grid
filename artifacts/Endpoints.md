# The Grid: API endpoints

Every endpoint of the FastAPI server, grouped by module. The request and response schemas are described in [Schemas.md](Schemas.md); the rules behind them are in [Requirement.md](Requirement.md).

## Conventions

- **Base URL.** `http://localhost:8000` in development. There is no `/api` prefix.
- **Auth.** Send `Authorization: Bearer <access_token>` on every endpoint except the public ones. Missing or expired token: **401**. Signed in without the needed role: **403**.
- **Errors.** 404 for a missing item, 409 for a duplicate or a state conflict (already paid, already banned, form already published), 422 for an invalid body or query.
- **Lists.** Every list returns `Page[T]` and takes `page` and `size` query parameters (`PageParams`). Filters are read with `Annotated[XFilter, Query()]`.
- **Nothing is deleted.** Club data and logs are never deleted (§5). "Remove", "revoke", "lift", "undo" and "cancel" set a timestamp or status, and the row stays. The only true delete is a Trainer's own session material.
- **Actions.** A state change that isn't an edit is a `POST` to `/{id}/<verb>` (`/close`, `/lift`, `/undo`, `/cancel`, `/publish`).
- **Routers and services.** Each module is `app/routers/<module>.py` (HTTP only) plus `app/services/<module>.py` (rules and database work).

### Who column

| Shorthand | Meaning |
|---|---|
| Public | No sign-in needed. Visitors included. |
| Signed in | Any signed-in user, any role |
| Student | Has the STUDENT role. "Student, not banned" also checks for an active ban |
| M/A | The Manager or an Advisor |
| Advisor | Advisors only |
| Exec (scoped) | An Executive scoped to this item |
| Trainer (own) | A Trainer scoped to this session |
| Ext Trainer | An external Trainer (sees all sessions) |
| Owner | The user the row belongs to |

---

## 1. Auth (`routers/auth.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| POST | `/auth/google` | Public | `GoogleSignInRequest` | `TokenOut` | Sign in. 404 if the Google email has no account, so the client shows the register form. |
| POST | `/auth/register` | Public | `StudentRegisterRequest` | `TokenOut` (201) | First sign-in of a Visitor. Creates the User, StudentProfile and STUDENT role. 409 for a taken email, Student ID or handle. |
| POST | `/auth/refresh` | Public | `RefreshRequest` | `TokenOut` | Rotation: the old refresh token stops working. |
| POST | `/auth/logout` | Public | `RefreshRequest` | `MessageOut` | Revokes the refresh token. Always 200. |

## 2. Users and profiles (`routers/users.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/me` | Signed in | | `MeOut` | Fills `is_banned`, `has_announcement_permission` and `active_scopes`. The client picks panels from it. |
| PATCH | `/me` | Signed in | `MeUpdate` | `MeOut` | Email can't change. Profile fields must match the user's roles. |
| GET | `/users/{id}` | Public | | `UserPublicOut` | Name, picture and Codeforces handle only (§9) |
| GET | `/users` | M/A | query: `page`, `size`, `q?`, `role?` | `Page[UserOut]` | Search by name, email or Student ID |
| GET | `/mentions/search` | Signed in | query: `q` (min 2) | `list[MentionSearchItemOut]` | @-autocomplete in the Markdown editor |

## 3. Roles (`routers/roles.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/user-roles` | M/A | query: `role?`, `active_only?`, `page`, `size` | `Page[UserRoleOut]` | Role list and history |
| POST | `/managers` | Advisor | `UserIdRequest` | `UserRoleOut` (201) | 409 if a Manager exists or the user is an Executive |
| POST | `/executives` | Advisor | `UserIdRequest` | `UserRoleOut` (201) | 409 if the user is the Manager |
| POST | `/advisors` | Advisor | `UserIdRequest` | `UserRoleOut` (201) | An existing user becomes an Advisor |
| POST | `/advisors/new` | Advisor | `AdvisorCreate` | `UserRoleOut` (201) | Creates the account; Google sign-in links by email later |
| POST | `/advisors/leave` | Advisor | | `MessageOut` | 409 for the last remaining Advisor |
| POST | `/user-roles/{id}/remove` | See notes | | `UserRoleOut` | Sets `removed_at`. Manager, Executive, Advisor: Advisor only. Trainer: M/A. 409 for the last Advisor. |

## 4. Trainer invitations (`routers/trainer_invitations.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| POST | `/trainer-invitations` | M/A | `TrainerInvitationCreate` | `TrainerInvitationOut` (201) | Discriminated on `trainer_type`. EXTERNAL creates the User and ExternalTrainerProfile. Expires after 1 week. |
| GET | `/trainer-invitations` | M/A | query: `status?`, `page`, `size` | `Page[TrainerInvitationOut]` | |
| GET | `/me/trainer-invitations` | Signed in | | `list[TrainerInvitationOut]` | Invitations sent to me |
| POST | `/trainer-invitations/{id}/respond` | Owner (invitee) | `TrainerInvitationRespond` | `TrainerInvitationOut` | Accepting adds the TRAINER role. Assigning to a session is a scope (section 5). |

## 5. Scopes and announcement permissions (`routers/scopes.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| POST | `/scopes` | M/A | `ScopeCreate` | `ScopeOut` (201) | Also assigns a Trainer to a session (TRAINER scope on a SESSION) |
| GET | `/scopes` | M/A | query: `user_id?`, `target_type?`, `target_id?`, `active_only?` | `Page[ScopeOut]` | |
| POST | `/scopes/{id}/remove` | M/A | | `ScopeOut` | Sets `removed_at` |
| POST | `/announcement-permissions` | M/A | `UserIdRequest` | `AnnouncementPermissionOut` (201) | Executives only. 409 if already active. |
| GET | `/announcement-permissions` | M/A | | `list[AnnouncementPermissionOut]` | |
| POST | `/announcement-permissions/{id}/revoke` | M/A | | `AnnouncementPermissionOut` | Sets `revoked_at` |

## 6. Semesters (`routers/semesters.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/semesters` | Signed in | | `Page[SemesterOut]` | Newest first |
| GET | `/semesters/current` | Public | | `SemesterOut` | 404 if none is set |
| POST | `/semesters` | M/A | `SemesterCreate` | `SemesterOut` (201) | Becomes current; in the same transaction the old one is unset and its ACTIVE sessions are closed (`closed_by` stays empty). 409 for a duplicate. |
| POST | `/semesters/{id}/set-current` | M/A | | `SemesterOut` | Goes back to an existing semester. Closes the other semester's sessions and, if this one hasn't ended, reopens its automatically closed sessions. Force-ended sessions stay closed. 409 if already current. |
| PATCH | `/semesters/{id}` | M/A | `SemesterUpdate` | `SemesterOut` | End date only |

## 7. Sessions (`routers/sessions.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/sessions` | Public | query: `semester_id?`, `type?`, `status?` | `Page[SessionListItemOut]` | Current semester by default. Fills `trainers`. |
| GET | `/sessions/{id}` | Public | | `SessionOut` | |
| POST | `/sessions` | M/A | `SessionCreate` | `SessionOut` (201) | In the current semester. 409 if none is set. |
| PATCH | `/sessions/{id}` | M/A, Exec (scoped), Trainer (own) | `SessionUpdate` | `SessionOut` | Notifies enrolled Students |
| POST | `/sessions/{id}/close` | M/A | | `SessionOut` | Force-end. Automatic closing at semester end is a job. |
| POST | `/sessions/{id}/enroll` | Student, not banned | | `SessionEnrollmentOut` (201) | Beginner → CONFIRMED, others → PENDING. 409 if closed or already enrolled. |
| GET | `/sessions/{id}/enrollments` | M/A, Exec (scoped), Trainer (own), Ext Trainer | query: `status?`, `page`, `size` | `Page[SessionEnrollmentOut]` | Members list |
| POST | `/enrollments/{id}/decide` | M/A, Exec (scoped) | `EnrollmentDecision` | `SessionEnrollmentOut` | Intermediate and Advanced only. Can be called again to change the decision; 409 if nothing changes or the Student is banned. Notifies the Student. |
| GET | `/me/enrollments` | Student | | `list[SessionEnrollmentOut]` | |
| GET | `/sessions/{id}/materials` | Enrolled Student, M/A, Exec (scoped), Trainer (own), Ext Trainer | | `list[SessionMaterialOut]` | |
| POST | `/sessions/{id}/materials` | Trainer (own), Exec (scoped), M/A | `SessionMaterialCreate` | `SessionMaterialOut` (201) | |
| PATCH | `/materials/{id}` | Uploader, M/A | `SessionMaterialUpdate` | `SessionMaterialOut` | |
| DELETE | `/materials/{id}` | Uploader, M/A | | 204 | The only hard delete in the API |

## 8. Contests (`routers/contests.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/contests` | Public | query: `category?`, `internal_type?`, `upcoming?`, `page`, `size` | `Page[ContestListItemOut]` | Published only, unless M/A. Session Specific contests only for that session's members and staff. `upcoming=true` includes running contests and puts the soonest first, `false` gives finished ones. Otherwise newest first. |
| GET | `/contests/{id}` | Public | | `ContestOut` or `ContestAdminOut` | Admin view (with `password`) for M/A, Exec (scoped) and Trainer (own). Fills `registration_count` and `my_registration`. Needs an optional-user dependency. |
| POST | `/contests` | M/A; Trainer (own) for SESSION_SPECIFIC | `ContestCreate` | `ContestAdminOut` (201) | Discriminated on `category`. Creates the registration form too. |
| PATCH | `/contests/{id}` | M/A, Exec (scoped) | `InternalContestUpdate` or `ExternalContestUpdate` | `ContestAdminOut` | Merged and re-checked. An unknown field, or one from the other category, is a 422. Notifies registered Students. |
| POST | `/contests/{id}/publish` | M/A, Exec (scoped) | | `ContestAdminOut` | Publishes the contest and locks its form (§6.8). Internal only: an external contest is always public (409). |
| POST | `/contests/{id}/payment-deadline` | M/A, Exec (scoped) | `PaymentDeadlineExtend` | `ContestAdminOut` | Must be later than the current deadline |
| GET | `/contests/{id}/standings` | Public | | `list[ContestStandingOut]` | Unpaid Students left out. Syncing from the judge is a job. |

## 9. Seminars (`routers/seminars.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/seminars` | Public | query: `upcoming?`, `page`, `size` | `Page[SeminarListItemOut]` | `upcoming=true` puts the soonest first. Otherwise newest first. |
| GET | `/seminars/{id}` | Public | | `SeminarOut` | Fills `registration_count` and `my_registration` |
| POST | `/seminars` | M/A | `SeminarCreate` | `SeminarOut` (201) | Creates the registration form too |
| PATCH | `/seminars/{id}` | M/A, Exec (scoped) | `SeminarUpdate` | `SeminarOut` | Notifies registered Students |
| POST | `/seminars/{id}/publish` | M/A, Exec (scoped) | | `SeminarOut` | Locks the form |

## 10. Registration forms and registrations (`routers/registrations.py`)

`{item}` is `contests` or `seminars`.

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/{item}/{id}/form` | Public | | `RegistrationFormOut` | |
| PUT | `/{item}/{id}/form` | M/A, Exec (scoped); Trainer (own) for its Session Specific contest | `RegistrationFormCreate` | `RegistrationFormOut` | Replaces all fields. 409 once published. |
| POST | `/{item}/{id}/registrations` | Student, not banned | `RegistrationCreate` | `RegistrationOut` (201) | 409 until the form is published. Checks deadline, duplicates, the judge handle and the answers. A cancelled Student can register again. Free: confirmation notification. |
| GET | `/{item}/{id}/registrations` | M/A, Exec (scoped) | `RegistrationFilter` (query) | `Page[RegistrationAdminOut]` | Searchable by Student ID |
| POST | `/registrations/{id}/cancel` | Owner | | `RegistrationOut` | 409 if paid, or after the start |
| GET | `/me/registrations` | Student | query: `item_type?`, `page`, `size` | `Page[RegistrationOut]` | |

## 11. Payments (`routers/payments.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| POST | `/registrations/{id}/pay` | Owner | | `PaymentInitOut` | Starts an SSLCommerz session. ONLINE or HYBRID only. 409 if already paid. 502 if SSLCommerz doesn't respond, 503 if its keys aren't set. |
| POST | `/payments/sslcommerz/ipn` | SSLCommerz | `SSLCommerzCallback` (form data) | 200 | The source of truth. Re-validates `val_id` with SSLCommerz; ignores repeats. |
| POST | `/payments/sslcommerz/success` | SSLCommerz (browser redirect) | `SSLCommerzCallback` (form data) | Redirect to the client | Shows the result only. Never marks paid by itself. The client page is `/payments/success`, `/payments/fail` or `/payments/cancel`, with `?transaction_id=`. |
| POST | `/payments/sslcommerz/fail` | SSLCommerz (browser redirect) | `SSLCommerzCallback` (form data) | Redirect to the client | |
| POST | `/payments/sslcommerz/cancel` | SSLCommerz (browser redirect) | `SSLCommerzCallback` (form data) | Redirect to the client | |
| POST | `/registrations/{id}/payments/offline` | M/A, Exec (scoped) | | `PaymentOut` (201) | OFFLINE or HYBRID only. 409 after the payment deadline. Amount from the contest. Notifies the Student. |
| POST | `/payments/{id}/undo` | M/A, Exec (scoped) | | `PaymentOut` | Status UNDONE; the registration becomes unpaid, unless another payment still covers it |

## 12. Monthly ranking (`routers/rankings.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/rankings` | Public | query: `page`, `size` | `Page[MonthlyRankingListItemOut]` | Newest first |
| GET | `/rankings/latest` | Public | | `MonthlyRankingOut` | |
| GET | `/rankings/{year}/{month}` | Public | | `MonthlyRankingOut` | |

Generated by a job on the first day of each month.

## 13. Hall of Fame (`routers/hall_of_fame.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/hall-of-fame` | Public | | `list[HallOfFameOut]` | |
| POST | `/hall-of-fame` | M/A | `HallOfFameCreate` | `HallOfFameOut` (201) | |
| PATCH | `/hall-of-fame/{id}` | M/A | `HallOfFameUpdate` | `HallOfFameOut` | |

## 14. Hall of Shame (`routers/bans.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/hall-of-shame` | Public | | `list[BanPublicOut]` | Active bans only |
| GET | `/bans` | M/A | query: `status?`, `student_id?`, `page`, `size` | `Page[BanOut]` | |
| GET | `/bans/{id}` | M/A, the banned Student | | `BanOut` | |
| GET | `/me/bans` | Student | | `list[BanOut]` | My own bans, history included |
| POST | `/bans` | M/A | `BanCreate` | `BanOut` (201) | Students only. Takes effect at once, so `start_date` can't be in the future. 409 if one is active. Pauses enrollments and the registrations for events that aren't over, notifies. |
| POST | `/bans/{id}/lift` | M/A | | `BanOut` | LIFTED_EARLY. Resumes what was paused. Notifies. Ending at `end_date` is a job. |

## 15. AI features (`routers/ai.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| POST | `/me/ai-requests` | Student, not banned | `AIRequestCreate` | `AIRequestOut` (201) | 429 after 2 a day (Bangladesh time); a failed request doesn't count. 409 without a Codeforces handle or any solves. 502 if Codeforces or the AI fails, 503 if the AI key isn't set. |
| GET | `/me/ai-requests` | Student | query: `page`, `size` | `Page[AIRequestOut]` | |
| GET | `/me/ai-quota` | Student | | `AIQuotaOut` | |

## 16. Notifications (`routers/notifications.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/me/notifications` | Signed in | query: `unread_only?`, `page`, `size` | `Page[NotificationOut]` | Newest first |
| GET | `/me/notifications/unread-count` | Signed in | | `UnreadCountOut` | The bell badge |
| POST | `/me/notifications/read` | Signed in | `NotificationMarkReadRequest` | `MessageOut` | Other users' ids are skipped |
| POST | `/me/notifications/read-all` | Signed in | | `MessageOut` | |

## 17. Announcements and emails (`routers/announcements.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/announcements` | Public | query: `page`, `size` | `Page[AnnouncementOut]` | GLOBAL_IN_APP only |
| GET | `/announcements/{id}` | Public | | `AnnouncementOut` | GLOBAL_IN_APP, or staff of the item for the email kinds |
| POST | `/announcements` | See notes | `AnnouncementCreate` | `AnnouncementOut` (201) | GLOBAL_IN_APP: M/A or permitted Executive. GLOBAL_EMAIL: M/A. ITEM_EMAIL: M/A or Exec (scoped). Parses @mentions. Emails are sent after the response and logged as they go out. 409 if there is nobody to send to, 502 if Gmail can't be reached, 503 if it isn't set up. |
| GET | `/emails` | M/A | query: `item_type?`, `item_id?`, `page`, `size` | `Page[SentEmailOut]` | The email log |
| GET | `/emails/{id}` | M/A | | `SentEmailDetailOut` | Includes the body |

## 18. History page and uploads (`routers/history.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/history` | Public | | `HistoryPageOut` | Club info, committee and entries in one call |
| POST | `/history-entries` | M/A | `HistoryEntryCreate` | `HistoryEntryOut` (201) | Can move a finished external contest, which then leaves `GET /contests` |
| PATCH | `/history-entries/{id}` | M/A | `HistoryEntryUpdate` | `HistoryEntryOut` | |
| PUT | `/club-info` | M/A | `ClubInfoUpdate` | `ClubInfoOut` | Creates the row the first time |
| POST | `/uploads` | Signed in | `UploadFile` (multipart) | `UploadOut` (201) | JPG, PNG, GIF, WebP and PDF, up to 10 MB; 413 if larger, 415 for another type. Served from `GET /uploads/{name}` |

## 19. Audit log (`routers/audit.py`)

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/audit-logs` | M/A | `AuditLogFilter` (query) | `Page[AuditLogOut]` | Read-only. Written by the server on every change a signed-in user makes (`app/core/audit.py`). `entity_type` is the table's name. |

## 20. System

| Method | Path | Who | Request | Response | Notes |
|---|---|---|---|---|---|
| GET | `/health` | Public | | `{"status": "ok"}` | Checks the database connection |

---

## Scheduled jobs (no endpoint)

`python -m scripts.run_jobs` runs all of them once. Start it every 5 minutes with cron or Task Scheduler. Each job looks for work that is due, so an extra or missed run does no harm.

| Job | Does |
|---|---|
| Contest password email | 5 to 10 minutes before the start, emails the password to registered (and, for paid, paid) Students. Late payers get it until the contest ends |
| Ban expiry | Sets ACTIVE bans past `end_date` to ENDED, resumes paused registrations and enrollments, notifies the Student |
| Scope expiry | Sets `removed_at` on scopes past `expires_at` |
| Invitation expiry | Sets PENDING invitations past `expires_at` to EXPIRED |
| Session closing | On the semester's end date, closes its ACTIVE sessions. Moving the current semester's end date to the future reopens them |
| Event reminders | One EVENT_REMINDER notification, up to 24 hours before a contest or seminar |
| Contest standings sync | Every run during an internal contest, and once from 10 minutes after it ends. Gym and group contests on Codeforces need `CODEFORCES_API_KEY` |
| Monthly ranking | Publishes last month's ranking if it is missing. Top Solver: the sum of rating / 100 over problems solved for the first time that month (an unrated problem counts as 800). Top Contestant: the rating gained that month |

## Open questions

- **Executive scopes on sessions.** The permission matrix lets a scoped Executive edit a session and upload materials, but `ScopeCreate` allows any target. Confirm that EXECUTIVE scopes on SESSIONs are intended.
- **Who sees session materials.** Assumed: enrolled (confirmed or approved) Students plus the session's staff. The requirements don't say.
- **Hall of Fame deletes.** Not offered, because §5 forbids deleting club data.
- **Contest cancellation.** The requirements mention cancelled contests (refunds by hand) but no status for it. No endpoint until the model has one.
- **Who reads the audit log.** M/A is assumed.
