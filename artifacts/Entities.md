# The Grid: Entities, Attributes and Relationships

This file lists every entity in The Grid, with its attributes and how the entities relate. It comes from `the-grid-roles.md` (section 12 and the modules before it). The column types are suggestions for the database design. Everything else follows the agreed rules.

**How to read the tables**

- **Null?**: "no" means the value is required. "yes" means it can be empty.
- **Key**: PK is the primary key, FK is a foreign key (the table it points to is in the Notes), U means unique.
- `id` columns are an auto-increment integer or a UUID. Pick one style for the whole database.
- Suggested types: `string`, `text`, `markdown` (text written in Markdown), `integer`, `decimal`, `boolean`, `date`, `time`, `datetime`, `enum`, `json`, `image` and `file` (stored as a path or URL).

**Common fields.** Every item has a mandatory Markdown description, an optional cover photo, a creator and timestamps. The entities that carry them (sessions, session_materials, contests, seminars, history_entries, announcements) list these columns in their own tables. Hall of Fame entries use the person's own picture instead of a cover photo. Users use the profile picture.

## 1. List of Entities

| # | Entity | What it stores |
|---|---|---|
| 1 | users | Every account (the base record) |
| 2 | student_profiles | Student ID and judge handles |
| 3 | external_trainer_profiles | Extra details of external Trainers |
| 4 | advisor_profiles | Extra details of Advisors |
| 5 | user_roles | Which roles each user holds |
| 6 | trainer_invitations | Invitations sent to Trainers |
| 7 | scopes | Executive scopes and Trainer session assignments |
| 8 | announcement_permissions | Executives allowed to post club-wide announcements |
| 9 | semesters | The current and past semesters |
| 10 | sessions | Beginner, Intermediate and Advanced sessions |
| 11 | session_enrollments | Students enrolled in sessions |
| 12 | session_materials | Documents, snippets and links uploaded to a session |
| 13 | contests | Internal and external contests |
| 14 | contest_standings | Ranklist rows of internal contests |
| 15 | registration_forms | The registration form of an item |
| 16 | form_fields | The fields of a registration form |
| 17 | registrations | Student registrations for contests and seminars |
| 18 | registration_answers | Answers to the form fields |
| 19 | payments | Payment records for paid contests |
| 20 | seminars | Seminar events |
| 21 | monthly_rankings | One published ranking per month |
| 22 | ranking_entries | The top 3 rows of each ranking category |
| 23 | hall_of_fame_entries | All-time top performers |
| 24 | bans | Hall of Shame bans |
| 25 | ai_requests | AI insights and topic suggestions |
| 26 | notifications | In-app notifications |
| 27 | announcements | Global and item-specific announcements |
| 28 | sent_emails | Log of every email sent |
| 29 | mentions | @ mentions found in Markdown descriptions |
| 30 | history_entries | Past ICPC, IUPC and other history |
| 31 | history_images | Images of history entries |
| 32 | club_info | The club details on the History page |
| 33 | audit_logs | Log of every create, update and delete |

## 2. Accounts and Roles

### 2.1 users

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| email | string | no | U | The Google account. Cannot be edited. |
| name | string | no | | |
| gender | enum | no | | MALE, FEMALE |
| phone_number | string | yes | | Optional. Shown on the History page for the Manager, Advisors and Executives. |
| profile_picture | image | no | | Defaults to the Google account image. |
| created_at | datetime | no | | |

### 2.2 student_profiles (one per Student)

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| user_id | id | no | PK, FK | Points to users.id |
| student_id | string | no | U | 8 digits, YYSDDNNN: YY is the admission year, S the admission semester (1, 2 or 3), DD the department (03 is CSE) and NNN the serial. Example: 23103243. |
| codeforces_handle | string | yes | U | Optional at registration. Required before registering for a Codeforces contest. Two Students cannot share a handle. |
| vjudge_handle | string | yes | U | Optional at registration. Required before registering for a Vjudge contest. Two Students cannot share a handle. |

Not stored, worked out when needed: admission year, admission semester, and whether the Student is a Fresher (their admission semester is the current semester or one of the previous two).

### 2.3 external_trainer_profiles (one per external Trainer)

Name and Gmail are in users.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| user_id | id | no | PK, FK | Points to users.id |
| organization | string | yes | | Optional |
| university_name | string | yes | | Optional |
| codeforces_profile | string | yes | | Optional |

### 2.4 advisor_profiles (one per Advisor)

Advisors are faculty members. They have a users row and no student profile.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| user_id | id | no | PK, FK | Points to users.id |
| room_number | string | yes | | Optional. Shown on the History page. |

### 2.5 user_roles

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| user_id | id | no | FK | Points to users.id |
| role | enum | no | | STUDENT, MANAGER, ADVISOR, EXECUTIVE, TRAINER |
| trainer_type | enum | yes | | INTERNAL or EXTERNAL. Only for role TRAINER. |
| assigned_by | id | yes | FK | Points to users.id. Empty for the first Advisor, who is seeded by the developer. |
| assigned_at | datetime | no | | |
| removed_at | datetime | yes | | Empty while the role is active. |

A removed Manager, Executive or internal Trainer keeps the STUDENT role.

### 2.6 trainer_invitations

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| invitee_user_id | id | no | FK | Points to users.id |
| invited_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| status | enum | no | | PENDING, ACCEPTED, DECLINED, EXPIRED |
| invited_at | datetime | no | | |
| responded_at | datetime | yes | | |
| expires_at | datetime | no | | 1 week after invited_at. The status becomes EXPIRED if the invitation is not accepted by then. |

When an invitation is accepted, the Manager or an Advisor assigns the Trainer to a session. The assignment is a row in scopes.

### 2.7 scopes

Covers Executive scopes and Trainer session assignments.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| user_id | id | no | FK | Points to users.id |
| role | enum | no | | EXECUTIVE or TRAINER |
| target_type | enum | no | | SESSION, CONTEST, SEMINAR and so on |
| target_id | id | no | | The one item (scopes are per instance, for example "Contest #5") |
| granted_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| granted_at | datetime | no | | |
| expires_at | datetime | yes | | Set when the scope ends automatically at the event's end |
| removed_at | datetime | yes | | Set when the scope is removed by hand |

One person can have several scopes. Two Trainers can have a scope on the same session.

### 2.8 announcement_permissions

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| user_id | id | no | FK | Points to users.id (the Executive) |
| granted_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| granted_at | datetime | no | | |
| revoked_at | datetime | yes | | |

## 3. Semesters and Sessions

### 3.1 semesters

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| year | integer | no | | |
| semester_number | integer | no | | 1 Spring, 2 Summer, 3 Fall. The pair (year, semester_number) is unique. |
| end_date | date | no | | Sessions close automatically on this date |
| is_current | boolean | no | | Only one semester is current at a time |
| set_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| set_at | datetime | no | | |

### 3.2 sessions

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| semester_id | id | no | FK | Points to semesters.id |
| type | enum | no | | BEGINNER, INTERMEDIATE, ADVANCED |
| name | string | no | | |
| description | markdown | no | | Common field |
| cover_photo | image | yes | | Common field. A default image is used if empty. |
| day_of_week | enum | no | | The session repeats weekly |
| time | time | no | | |
| room | string | no | | |
| syllabus | markdown | no | | Syllabus or curriculum |
| status | enum | no | | ACTIVE, CLOSED |
| closed_at | datetime | yes | | |
| closed_by | id | yes | FK | Points to users.id. Set when closed with the force-end button. |
| created_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| created_at, updated_at | datetime | no | | |

The Trainers of a session are found through scopes (role TRAINER, target_type SESSION).

### 3.3 session_enrollments

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| session_id | id | no | FK | Points to sessions.id |
| student_id | id | no | FK | Points to users.id. The pair (session_id, student_id) is unique. |
| status | enum | no | | CONFIRMED, PENDING, APPROVED, REJECTED, PAUSED |
| enrolled_at | datetime | no | | |
| decided_by | id | yes | FK | Points to users.id. For Intermediate and Advanced approval. |
| decided_at | datetime | yes | | |

Beginner enrollments are CONFIRMED at once. Intermediate and Advanced enrollments are PENDING until the Manager, an Advisor or a scoped Executive decides, based on the Selection contest standings. PAUSED means the Student is banned.

### 3.4 session_materials

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| session_id | id | no | FK | Points to sessions.id |
| kind | enum | no | | DOCUMENT, CODE_SNIPPET, PROBLEM_LINK, OTHER |
| title | string | no | | |
| content | text or file | no | | A file, a link or text, depending on the kind |
| description | markdown | no | | Common field |
| cover_photo | image | yes | | Common field |
| created_by | id | no | FK | Points to users.id. This is the uploader. Only the uploader edits or deletes it, besides the Manager and Advisors. |
| created_at, updated_at | datetime | no | | |

## 4. Contests

### 4.1 contests

One table holds both categories. Columns that apply to only one category are empty for the other.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| category | enum | no | | INTERNAL, EXTERNAL |
| title | string | no | | |
| description | markdown | no | | Common field |
| cover_photo | image | yes | | Common field |
| created_by | id | no | FK | Points to users.id |
| created_at, updated_at | datetime | no | | |

Internal contests only:

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| internal_type | enum | yes | | WEEKLY, MONTHLY, BATTLE_OF_INTELLECTS, SELECTION, SESSION_SPECIFIC, LONG. More can be added. |
| session_id | id | yes | FK | Points to sessions.id. Only for SESSION_SPECIFIC contests. |
| judge | enum | yes | | CODEFORCES, VJUDGE |
| link | string | yes | | Link to the contest on the judge |
| password | string | yes | | Empty if the contest is not private |
| start_time | datetime | yes | | |
| end_time | datetime | yes | | A Long contest runs 3 to 7 days |
| registration_deadline | datetime | yes | | Set at creation |
| fee_type | enum | yes | | FREE, PAID |
| payment_method | enum | yes | | ONLINE, OFFLINE, HYBRID. Only if PAID. |
| amount | decimal | yes | | Only if PAID |
| offline_payment_date | date | yes | | Only for OFFLINE or HYBRID |
| offline_payment_place | string | yes | | Only for OFFLINE or HYBRID |
| payment_deadline | datetime | yes | | For offline payments. Can be extended. |
| is_published | boolean | yes | | The registration form is locked after publishing |

External contests only:

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| host_university | string | yes | | |
| contest_date | date | yes | | |
| links | json | yes | | Links to the organizer's websites |
| standings_link | string | yes | | Added after the contest |
| problemset_link | string | yes | | Added after the contest |
| editorial_link | string | yes | | Added after the contest |

External contests have no registration.

### 4.2 contest_standings

Internal contests only. Pulled from the judge when the contest ends. Only Students who registered and, in paid contests, paid appear here.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| contest_id | id | no | FK | Points to contests.id |
| student_id | id | no | FK | Points to users.id |
| rank | integer | no | | |
| problems_solved | integer | no | | |
| penalty | integer | no | | |
| details | json | yes | | Per-problem results and times |
| synced_at | datetime | no | | |

## 5. Registration Forms, Registrations and Payments

### 5.1 registration_forms

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| item_type | enum | no | | CONTEST, SEMINAR and so on |
| item_id | id | no | | The item the form belongs to. One form per item. |
| is_published | boolean | no | | The form cannot be edited after publishing |

### 5.2 form_fields

The form starts as a blank page. The creator adds fields.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| form_id | id | no | FK | Points to registration_forms.id |
| label | string | no | | |
| field_type | enum | no | | TEXT_BOX, CHECKBOX, SELECTION |
| options | json | yes | | The choices, for checkbox and selection fields |
| is_required | boolean | no | | |
| position | integer | no | | Order of the field in the form |

### 5.3 registrations

For contests and seminars.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| item_type | enum | no | | CONTEST or SEMINAR |
| item_id | id | no | | The (item_type, item_id, student_id) combination is unique. |
| student_id | id | no | FK | Points to users.id |
| status | enum | no | | REGISTERED, CANCELLED, PAUSED (paused by a ban) |
| payment_status | enum | yes | | UNPAID, PAID. Paid contests only. |
| registered_at | datetime | no | | |
| cancelled_at | datetime | yes | | |

### 5.4 registration_answers

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| registration_id | id | no | FK | Points to registrations.id |
| field_id | id | no | FK | Points to form_fields.id. The pair (registration_id, field_id) is unique. |
| value | text | yes | | |

### 5.5 payments

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| registration_id | id | no | FK | Points to registrations.id |
| amount | decimal | no | | |
| method | enum | no | | ONLINE, OFFLINE |
| status | enum | no | | SUCCESS, FAILED, UNDONE |
| gateway | string | yes | | SSLCommerz. Online only. |
| transaction_id | string | yes | | Online only |
| paid_at | datetime | yes | | |
| marked_by | id | yes | FK | Points to users.id. Offline only: who marked it paid. |
| undone_by | id | yes | FK | Points to users.id |
| undone_at | datetime | yes | | The record and its logs remain after an undo |

A failed or abandoned online payment leaves the registration UNPAID, and the Student can retry.

## 6. Seminars

### 6.1 seminars

Registrations for seminars use the registrations table and a registration form.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| title | string | no | | |
| description | markdown | no | | Common field |
| cover_photo | image | yes | | The cover photo is the announcement poster |
| start_time | datetime | no | | Registration stays open until it starts |
| room | string | no | | |
| speaker | text | no | | Text only, no profile |
| created_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| created_at, updated_at | datetime | no | | |

## 7. Monthly Ranking, Hall of Fame and Hall of Shame

### 7.1 monthly_rankings

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| year | integer | no | | The pair (year, month) is unique |
| month | integer | no | | |
| published_at | datetime | no | | Published automatically on the first day of each month. Old months are kept. |

### 7.2 ranking_entries

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| monthly_ranking_id | id | no | FK | Points to monthly_rankings.id |
| category | enum | no | | TOP_SOLVER, TOP_CONTESTANT |
| subcategory | enum | no | | FRESHER, FEMALE, GENERAL |
| position | integer | no | | 1 to 3 |
| student_id | id | no | FK | Points to users.id |
| score | decimal | no | | The formulas are not defined yet |

### 7.3 hall_of_fame_entries

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| name | string | no | | |
| codeforces_profile | string | no | | |
| picture | image | no | | The person's own image. No cover photo. |
| description | markdown | no | | Their achievements |
| user_id | id | yes | FK | Points to users.id. Empty for alumni without an account. |
| added_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| created_at | datetime | no | | |

### 7.4 bans

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| student_id | id | no | FK | Points to users.id. Only one ACTIVE ban per Student at a time. |
| reason | markdown | no | | Mandatory |
| evidence | file | yes | | Optional attachment |
| start_date | date | no | | |
| end_date | date | no | | Mandatory. A ban always has a duration. |
| status | enum | no | | ACTIVE, ENDED, LIFTED_EARLY |
| created_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| lifted_by | id | yes | FK | Points to users.id |
| lifted_at | datetime | yes | | |

The public Hall of Shame list shows only the name and the ban date. The Manager, Advisors and the banned person see everything. After a ban ends it stays as history, but it is not visible to everyone.

## 8. AI Features

### 8.1 ai_requests

The input is always the Student's last 50 Codeforces solves. A Student gets 2 requests per day, counting both types together.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| student_id | id | no | FK | Points to users.id |
| type | enum | no | | INSIGHTS, TOPIC_SUGGESTION |
| requested_at | datetime | no | | |
| result | text | no | | Saved, so the Student can look back at it |

## 9. Notifications, Announcements, Emails and Mentions

### 9.1 notifications

In-app only. Created by the system and kept forever.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| recipient_id | id | no | FK | Points to users.id |
| kind | enum | no | | ITEM_CHANGE, PERSONAL |
| type | enum | yes | | For PERSONAL: BAN, UNBAN, MENTION, PAYMENT_RECEIVED, EVENT_REMINDER, REGISTRATION_CONFIRMED, ENROLLMENT_APPROVED, ENROLLMENT_REJECTED |
| item_type | enum | yes | | The item the notification is about |
| item_id | id | yes | | |
| message | text | no | | |
| read_state | enum | no | | READ, UNREAD |
| created_at | datetime | no | | |

An ITEM_CHANGE notification goes to everyone registered for the item whenever anything in it changes.

### 9.2 announcements

No expiry date.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| title | string | no | | |
| description | markdown | no | | The announcement text. Common field. |
| cover_photo | image | yes | | Common field |
| kind | enum | no | | GLOBAL_IN_APP, GLOBAL_EMAIL, ITEM_EMAIL |
| item_type | enum | yes | | Only for ITEM_EMAIL |
| item_id | id | yes | | Only for ITEM_EMAIL |
| created_by | id | no | FK | Points to users.id |
| created_at | datetime | no | | |

Global in-app announcements are visible to everyone, including Visitors. A global email goes to everyone registered. An item-specific email goes to everyone registered for that item.

### 9.3 sent_emails

Every email that is sent is logged.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| email_type | enum | no | | MANUAL, SYSTEM_GENERATED |
| system_email_kind | enum | yes | | CONTEST_PASSWORD, RULE_BOOK and so on. Only for SYSTEM_GENERATED. |
| announcement_id | id | yes | FK | Points to announcements.id |
| item_type | enum | yes | | The item the email is about |
| item_id | id | yes | | |
| recipient_id | id | no | FK | Points to users.id |
| recipient_email | string | no | | |
| sent_by | id | yes | FK | Points to users.id. Empty for system emails, which are sent from the dedicated Google account. |
| subject | string | no | | |
| body | text | no | | System emails use the template "Dear User," then the message, then "Regards, The Grid" |
| sent_at | datetime | no | | |

### 9.4 mentions

Taken from the Markdown descriptions. Each mention creates a MENTION notification.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| source_type | enum | no | | Where the @ was written |
| source_id | id | no | | |
| mentioned_user_id | id | no | FK | Points to users.id |

## 10. History Page

### 10.1 history_entries

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| external_contest_id | id | yes | FK | Points to contests.id. Set when the entry is a finished external contest, moved here by hand. |
| entry_type | enum | no | | ICPC, IUPC and so on |
| title | string | no | | |
| year | integer | no | | |
| results | markdown | yes | | History and ranks |
| description | markdown | no | | Common field |
| cover_photo | image | yes | | Common field. Can be used as the main image. |
| created_by | id | no | FK | Points to users.id (the Manager or an Advisor) |
| created_at, updated_at | datetime | no | | |

### 10.2 history_images

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| history_entry_id | id | no | FK | Points to history_entries.id |
| image | image | no | | |

### 10.3 club_info

One record only. It holds the club details shown on the History page.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| description | markdown | no | | |
| updated_by | id | no | FK | Points to users.id |
| updated_at | datetime | no | | |

The current Manager, Advisors and Executives on the History page come from user_roles. Their email and phone number come from users, and the room number of Advisors from advisor_profiles.

## 11. Audit Log

### 11.1 audit_logs

Append-only. Reads are not logged. No role can delete logs.

| Column | Type | Null? | Key | Notes |
|---|---|---|---|---|
| id | id | no | PK | |
| actor_id | id | no | FK | Points to users.id (who did it) |
| action | enum | no | | CREATE, UPDATE, DELETE |
| entity_type | string | no | | The table that changed |
| entity_id | id | no | | |
| created_at | datetime | no | | When it happened |
| details | json | yes | | What changed |

## 12. Relationships

### 12.1 Relationship Table

"1" means exactly one, "0..1" means zero or one, and "N" means many.

| Parent | Child | Cardinality | Foreign key | Notes |
|---|---|---|---|---|
| users | student_profiles | 1 to 0..1 | student_profiles.user_id | Only Students have one |
| users | external_trainer_profiles | 1 to 0..1 | external_trainer_profiles.user_id | Only external Trainers |
| users | advisor_profiles | 1 to 0..1 | advisor_profiles.user_id | Only Advisors |
| users | user_roles | 1 to N | user_roles.user_id | A person can hold several roles |
| users | trainer_invitations | 1 to N | trainer_invitations.invitee_user_id | Also invited_by |
| users | scopes | 1 to N | scopes.user_id | Also granted_by |
| users | announcement_permissions | 1 to N | announcement_permissions.user_id | Also granted_by |
| users | session_enrollments | 1 to N | session_enrollments.student_id | Also decided_by |
| users | registrations | 1 to N | registrations.student_id | |
| users | contest_standings | 1 to N | contest_standings.student_id | |
| users | ranking_entries | 1 to N | ranking_entries.student_id | |
| users | hall_of_fame_entries | 1 to 0..N | hall_of_fame_entries.user_id | Optional link. Also added_by. |
| users | bans | 1 to N | bans.student_id | One ACTIVE ban at a time. Also created_by and lifted_by. |
| users | ai_requests | 1 to N | ai_requests.student_id | |
| users | notifications | 1 to N | notifications.recipient_id | |
| users | announcements | 1 to N | announcements.created_by | |
| users | sent_emails | 1 to N | sent_emails.recipient_id | Also sent_by |
| users | mentions | 1 to N | mentions.mentioned_user_id | |
| users | audit_logs | 1 to N | audit_logs.actor_id | |
| users | sessions, contests, seminars, session_materials, history_entries | 1 to N | created_by | The creator of each item |
| semesters | sessions | 1 to N | sessions.semester_id | |
| sessions | session_enrollments | 1 to N | session_enrollments.session_id | |
| sessions | session_materials | 1 to N | session_materials.session_id | |
| sessions | contests | 1 to 0..N | contests.session_id | Only SESSION_SPECIFIC contests |
| contests | contest_standings | 1 to N | contest_standings.contest_id | Internal contests only |
| contests | history_entries | 1 to 0..1 | history_entries.external_contest_id | A finished external contest moved to History |
| registration_forms | form_fields | 1 to N | form_fields.form_id | |
| registrations | registration_answers | 1 to N | registration_answers.registration_id | |
| form_fields | registration_answers | 1 to N | registration_answers.field_id | |
| registrations | payments | 1 to N | payments.registration_id | For example one failed attempt, then one successful one |
| monthly_rankings | ranking_entries | 1 to N | ranking_entries.monthly_ranking_id | |
| history_entries | history_images | 1 to N | history_images.history_entry_id | |
| announcements | sent_emails | 1 to 0..N | sent_emails.announcement_id | |

### 12.2 Links to Items (item_type and item_id)

These columns point to one of several tables, depending on `item_type`. The database cannot enforce a foreign key on them, so the application checks them. The alternative is one nullable foreign key column per item type.

| Table | Points to |
|---|---|
| scopes | sessions, contests, seminars (target_type, target_id) |
| registration_forms | contests, seminars |
| registrations | contests, seminars |
| notifications | the item the notification is about |
| announcements | the item of an ITEM_EMAIL announcement |
| sent_emails | the item the email is about |
| mentions | the item whose description contains the @ (source_type, source_id) |
| audit_logs | the table and row that changed (entity_type, entity_id) |

### 12.3 Diagram

```mermaid
erDiagram
    users ||--o| student_profiles : "has"
    users ||--o| external_trainer_profiles : "has"
    users ||--o| advisor_profiles : "has"
    users ||--o{ user_roles : "holds"
    users ||--o{ trainer_invitations : "receives"
    users ||--o{ scopes : "is scoped by"
    users ||--o{ announcement_permissions : "is granted"
    users ||--o{ session_enrollments : "enrolls"
    users ||--o{ registrations : "registers"
    users ||--o{ contest_standings : "ranks in"
    users ||--o{ ranking_entries : "appears in"
    users ||--o{ bans : "is banned by"
    users ||--o{ ai_requests : "requests"
    users ||--o{ notifications : "receives"
    users ||--o{ announcements : "posts"
    users ||--o{ sent_emails : "receives"
    users ||--o{ mentions : "is mentioned in"
    users ||--o{ audit_logs : "acts in"
    users |o--o{ hall_of_fame_entries : "may have"
    semesters ||--o{ sessions : "has"
    sessions ||--o{ session_enrollments : "has"
    sessions ||--o{ session_materials : "has"
    sessions ||--o{ contests : "has session contests"
    contests ||--o{ contest_standings : "has"
    contests |o--o| history_entries : "moves to"
    contests ||--o| registration_forms : "has"
    seminars ||--o| registration_forms : "has"
    registration_forms ||--o{ form_fields : "has"
    registrations ||--o{ registration_answers : "has"
    form_fields ||--o{ registration_answers : "answered by"
    registrations ||--o{ payments : "has"
    monthly_rankings ||--o{ ranking_entries : "has"
    history_entries ||--o{ history_images : "has"
    announcements |o--o{ sent_emails : "sends"
```

## 13. Constraints

- `users.email` is unique. `student_profiles.student_id`, `codeforces_handle` and `vjudge_handle` are unique.
- At most one active Manager at a time. A new Manager can only be appointed after the old one is removed.
- At least one active Advisor at all times. The last Advisor cannot leave.
- A Manager cannot also hold the Executive role.
- Only Students who are not banned can register for contests and seminars or enroll in sessions.
- A Student can register once per contest and once per seminar, and can enroll once per session.
- A Student needs a handle for the contest's judge before registering for that contest.
- A paid registration cannot be cancelled. An unpaid one can.
- A Student who has not paid gets no contest password and does not appear in the standings. They stay unpaid, and are not cancelled, even after the contest starts.
- Registration forms cannot be edited after the item is published.
- Executives cannot create contests. Trainers can create only Session Specific contests, only for their own session.
- An internal Trainer sees only their own session. An external Trainer can view all sessions but creates things only for their own.
- Every ban has an end date. A Student has at most one active ban at a time.
- A Trainer invitation that is not accepted within 1 week becomes EXPIRED.
- A Student gets at most 2 AI requests per day.
- Notifications are kept forever. Every email that is sent is logged.
- No role can delete club data or logs. Every create, update and delete is written to the audit log.

## 14. Enumerated Values

| Name | Values |
|---|---|
| gender | MALE, FEMALE |
| role | STUDENT, MANAGER, ADVISOR, EXECUTIVE, TRAINER |
| trainer_type | INTERNAL, EXTERNAL |
| trainer invitation status | PENDING, ACCEPTED, DECLINED, EXPIRED |
| scope role | EXECUTIVE, TRAINER |
| scope target type | SESSION, CONTEST, SEMINAR (more can be added) |
| semester_number | 1 (Spring), 2 (Summer), 3 (Fall) |
| session type | BEGINNER, INTERMEDIATE, ADVANCED |
| session status | ACTIVE, CLOSED |
| session enrollment status | CONFIRMED, PENDING, APPROVED, REJECTED, PAUSED |
| session material kind | DOCUMENT, CODE_SNIPPET, PROBLEM_LINK, OTHER |
| contest category | INTERNAL, EXTERNAL |
| internal contest type | WEEKLY, MONTHLY, BATTLE_OF_INTELLECTS, SELECTION, SESSION_SPECIFIC, LONG (more can be added) |
| judge | CODEFORCES, VJUDGE |
| fee type | FREE, PAID |
| payment method | ONLINE, OFFLINE, HYBRID |
| registration status | REGISTERED, CANCELLED, PAUSED |
| registration payment status | UNPAID, PAID |
| payment record status | SUCCESS, FAILED, UNDONE |
| form field type | TEXT_BOX, CHECKBOX, SELECTION |
| ranking category | TOP_SOLVER, TOP_CONTESTANT |
| ranking subcategory | FRESHER, FEMALE, GENERAL |
| ban status | ACTIVE, ENDED, LIFTED_EARLY |
| AI request type | INSIGHTS, TOPIC_SUGGESTION |
| notification kind | ITEM_CHANGE, PERSONAL |
| personal notification type | BAN, UNBAN, MENTION, PAYMENT_RECEIVED, EVENT_REMINDER, REGISTRATION_CONFIRMED, ENROLLMENT_APPROVED, ENROLLMENT_REJECTED |
| notification state | READ, UNREAD |
| announcement kind | GLOBAL_IN_APP, GLOBAL_EMAIL, ITEM_EMAIL |
| email type | MANUAL, SYSTEM_GENERATED |
| system email kind | CONTEST_PASSWORD, RULE_BOOK (more will be added) |
| history entry type | ICPC, IUPC (more can be added) |
| audit action | CREATE, UPDATE, DELETE |

## 15. Still Open

- The formulas behind `ranking_entries.score` (Top Solver and Top Contestant).
- The remaining profile fields, if any, beyond those in users and the profile tables.
- Free slot generation from trainer routines. It is a planned feature and would need its own tables later.
- More AI features, handle verification and more system email kinds. Each may add columns or tables.