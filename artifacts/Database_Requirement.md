# The Grid: A Competitive Programming Club for IUBAT

## 1. Roles

The system has six roles: User, Student, Manager, Advisor, Executive and Trainer.

A person with no account is a Visitor. A Visitor is not a role. They can see public data (History, Hall of Fame, the Hall of Shame list, global announcements, public profiles and so on) without signing in.

## 2. Authentication and Registration

- Sign-in is through Google only.
- A Visitor can register with their Google account, which creates a Student account.
- The only non-students are Advisors and External Trainers. They cannot self-register.
- The first Advisor is seeded by the developer. Later Advisors are added by existing Advisors.
- Trainers are invited by an Advisor or the Manager, and become Trainers when they accept (see 3.6).

## 3. Role Descriptions

### 3.1 User

The base record every account has.

- Email (Google account)
- ID
- Name
- Gender (mandatory for everyone): Male or Female

### 3.2 Student

A university student, and also a User.

- Student ID (unique). The format is YYS: YY is the admission year and S is the admission semester (1, 2 or 3).
- Picture (defaults to the Google profile picture)
- Codeforces handle (optional at registration)
- Vjudge handle (optional at registration)
- A handle for a contest's judge is required before registering for that contest (see 6.1).
- Handle verification is planned for a later version. For now handles are not verified.

### 3.3 Manager

A Student with extended powers, appointed by an Advisor.

- Only one Manager exists at a time. The position is allowed to stay empty.
- Can manage sessions, contests and almost everything else in the club.
- Can create contests and scope Executives and Trainers to specific things.
- Can add and remove Trainers.
- Cannot touch Advisors, add or remove Managers, or add or remove Executives.
- Cannot be an Executive at the same time.
- A new Manager can only be appointed after the current one has been removed.
- A removed Manager becomes a normal Student.

### 3.4 Advisor

A faculty member.

- Multiple Advisors can exist, and at least one must exist at all times.
- Has the highest authority. Everything the Manager can do, the Advisor can do too.
- Can add and remove Advisors, Managers, Executives and Trainers.
- Can create contests and scope Executives and Trainers.
- Can leave on their own, but the system blocks the last remaining Advisor from leaving.
- Cannot delete club data or logs.

### 3.5 Executive

A Student with limited, scoped powers. Multiple Executives can exist.

- Can only add, edit and delete things they are scoped to, such as a particular session, contest or seminar.
- Cannot create a contest from scratch. The Manager or an Advisor creates it and then scopes the Executive to it.
- Added and removed by an Advisor.
- Scoped by the Manager or an Advisor, per instance (for example "Contest #5", not "all contests").
- Can hold several scopes at once.
- A scope can expire automatically when the event's time is up, or be removed manually. The person scoping chooses, and both options are available.
- An Executive scoped to a paid contest can collect offline payments for it (see 6.9).
- A removed Executive becomes a normal Student.

### 3.6 Trainer

Either a Student (internal) or an outside person (external).

- Is invited by the Manager or an Advisor. When the invitation is accepted, the Manager or an Advisor assigns them to a session. Being assigned to a session is the same as being scoped to it. An invitee can accept or decline. An invitation that is not accepted within 1 week becomes EXPIRED.
- Added and removed by the Manager or an Advisor.
- Two Trainers can share one session.
- Can upload documents, code snippets, problem links and other attachments to their session, and can create contests for their own session only (see 6.2).
- Can edit and delete only their own uploads.
- A removed internal Trainer becomes a normal Student.

**Internal Trainer (a Student)**
- Can see and manage only the session they are scoped to.
- Cannot see anything outside that session, including other sessions' members and contest results.

**External Trainer (an outside person)**
- Is a special case. Can view all details of all sessions, including members and contest results.
- Can create or upload things only for their own session.
- Details: Name and Gmail (required), plus Organization, University Name and Codeforces profile (optional).

## 4. Role Combinations

- A Student can hold several roles at once, for example Student and Executive, or Student and Trainer.
- A Manager cannot also be an Executive.
- A Manager can also be a Trainer. In that case the Manager scopes themselves to the sessions they train, and the system treats them as a Trainer in that panel.
- A Manager or Advisor who is also a Trainer creates any contest other than a session-specific one from their Manager or Advisor panel, not from the Trainer panel.
- Each role gets its own view panel (Student, Manager, Trainer and so on), so the Trainer's limited view never mixes with the Manager's full access.

## 5. System-Wide Rules

- No role can delete club data or logs. This includes Advisors.
- There must always be at least one Advisor.
- Only one Manager can exist at a time, and the position may be empty.
- A Manager cannot also be an Executive.
- Every item in the project has a mandatory description field. The description is a Markdown (.md) text.
- Every create, update and delete action is logged with who did it and when. Reads are not logged.
- Cover photos are optional on every item. Each section has a default image that is used when no cover photo is given. User profiles use the profile picture instead, which falls back to the Google account image.
- The @ mention works only inside Markdown descriptions. Mentioning someone highlights their name, links to their profile and sends them a notification.
- There are no comments anywhere in the system.

## 6. Modules

### 6.1 Contests

There are two types of contests: internal and external.

#### Internal Contests

Organized by the university. Subtypes include, but are not limited to:

- Weekly
- Monthly
- Battle of Intellects (a grand contest held each semester)
- Selection
- Session Specific
- Long (held online on Vjudge, runs for 3 to 7 days)

Internal contests are all treated the same way. A Long contest is simply an internal contest with a longer duration.

Each internal contest has:

- Title and type
- Description (mandatory, Markdown)
- Judge (Codeforces or Vjudge)
- Link
- Password (if it is a private contest)
- Start and end time
- Registration deadline (set at creation)
- Paid or free (chosen at creation)
- List of registered people
- Standings

**Who creates and manages contests**

- The Manager or an Advisor creates internal contests from scratch.
- The Manager or an Advisor scopes an Executive to an existing contest. An Executive cannot create a contest from scratch.
- A Trainer can create only Session Specific contests, and only for their own session.

**Registration**

- Only Students can register. Visitors cannot take part.
- A Student must have a handle for the contest's judge before registering. If the handle is missing, the registration form blocks them until they add it to their profile.
- Registration closes at the deadline.
- A Student can cancel their registration, unless the contest is paid and they have paid.
- The contest password is sent by email to registered Students (in a paid contest, only to those who have paid). It can be sent by hand as an item-specific email announcement (see section 8), or generated by the system 5 minutes before the contest starts.

**Paid contests**

Whether a contest is free or paid is decided when it is created. Battle of Intellects and Monthly contests are usually paid, but this is not fixed. Payment is described in section 6.9.

**Standings**

- Standings are pulled automatically from the contest's judge. They show the standard CP ranklist with penalties and times.
- Standings are synced when the contest ends. If a judge has no API, a separate script for that judge fetches the details instead.
- A Student without a handle for the judge cannot participate, so every participant can appear in the standings.
- Contest results feed the monthly ranking and the Hall of Fame (to be defined in a later module).

**Selection contests**

A Selection contest is a normal internal contest with normal standings. The Manager or a scoped Executive later uses the standings to decide who is approved into the Intermediate or Advanced session (see 6.2).

**Session Specific contests**

A Session Specific contest belongs to one session and is available only to that session's students. It is mainly used to measure progress.

#### External Contests

Organized by other universities or bodies, such as ICPC, IUPCs and the Girl's Programming Contest.

- The system has no registration for external contests.
- When an organization announces a contest, an entry is created on the website with the contest's information and links to the organizer's website.
- Each entry has: title, host university, date, description (mandatory, Markdown) and links.
- After the contest, the standings, problemset and editorial links are added to the entry.
- Entries are created and edited by the Manager, an Advisor or a scoped Executive.
- Once an ICPC or IUPC contest is done, the Manager or an Advisor moves its entry from the external contests list to the History page by hand (see 6.10).

### 6.2 Sessions

Several sessions run in parallel each semester. Sessions have no numbers or levels. The three types are:

- Beginner Session, conducted by internal Trainers (Students)
- Intermediate Session, conducted by internal Trainers (Students)
- Advanced Session, conducted by an external Trainer

Each session has:

- Name and type
- Description (mandatory, Markdown)
- Day, time and room (lab)
- Trainer or Trainers
- Syllabus or curriculum

Sessions are created by the Manager or an Advisor. They repeat weekly until the semester ends. The system does not track attendance.

**Trainers for sessions**

- At the start of each semester, the Manager or an Advisor invites Trainers. Senior programmers have no role in the system. They can recommend people verbally.
- When an invited person accepts, the Manager or an Advisor assigns them to a session.
- Trainers can upload documents, code snippets, problem links from various judges and other attachments, and can create Session Specific contests for their session.
- Internal and external Trainers have the same abilities inside their own session. The difference is visibility: an external Trainer can view all sessions, including members and contest results, while an internal Trainer sees only their own.

**Membership**

- Students enroll themselves.
- Beginner Session: open to everyone. Enrolling confirms the Student immediately.
- Intermediate and Advanced Sessions: a Student enrolls, a Selection contest is held, and the Manager or a scoped Executive then approves Students based on the standings. Advisors can approve as well.

**Semester**

- At the beginning of each semester, the Manager or an Advisor sets the current semester for the whole system: the year and the semester (Spring = 1, Summer = 2, Fall = 3), plus the semester's end date.
- The current semester decides who counts as a Fresher in the Monthly Ranking (see 6.4).

**Closing a session**

- Sessions close automatically on the semester's end date.
- A session can also be closed at any time with a force-end button, used by the Manager or an Advisor.

### 6.3 Seminars

A seminar is an event where an external person is invited to speak. Seminars are free for everyone.

Each seminar has:

- Title
- Description (mandatory, Markdown)
- Time and room
- Speaker (plain text fields only, no profile)
- Cover photo or announcement poster (optional)

**Who manages seminars**

- The Manager or an Advisor creates the seminar event.
- An Executive scoped to a seminar can edit it and see its registrations.

**Registration**

- Registration is through a form. Only Students can register.
- There is no seat limit and no deadline set. Registration stays open until the seminar starts.
- A Student can cancel their registration.

### 6.4 Monthly Ranking

A ranking is published automatically on the first day of each month. Past months are kept as history.

**Categories**

- Top Solver
- Top Contestant

Each category has three subcategories: Top Fresher, Top Female and Top General. Each subcategory shows the top 3.

**Metrics** (all from Codeforces, for the last month)

- Top Solver: distinct Codeforces problems solved, weighted by problem difficulty.
- Top Contestant: performance in Codeforces rated contests.
- The exact formulas are not defined yet (see Open Items).

**Who is ranked**

Registered Students who have a Codeforces handle and are not banned.

**Subcategory rules**

- Female is taken from the Gender field in the profile.
- Fresher is taken from the Student ID. A Student is a Fresher if their admission semester is the current semester or one of the previous two (their first three semesters).
- A Fresher or Female who ranks high enough for Top General appears in General only, not in their own subcategory.
- A female Fresher who does not make General appears in Top Fresher, not in Top Female.

### 6.5 Hall of Fame

A list of all-time top performers, visible to everyone.

- Entries are added by the Manager or an Advisor.
- Alumni can be added. An account is not required.
- Each entry has: Name, Codeforces profile, the person's own Picture, and a Description (mandatory, Markdown) with their achievements.
- Entries use the person's picture. They have no cover photo.

### 6.6 Hall of Shame

A Student who cheats in a contest and is caught (manually) can be banned by the Manager or an Advisor. Only Students can be banned.

**The ban**

- Every ban has a duration. A ban cannot be permanent.
- A ban needs a reason (the mandatory description) and can have an optional evidence attachment.
- The Manager or an Advisor can lift a ban before its duration ends.
- The banned person is notified when banned and when unbanned.

**What a banned Student can do**

- Log in and view public information only.
- Cannot participate in anything as a Student, and is removed from the ranking for the length of the ban.
- Current contest registrations and session enrollments are paused.
- A banned Manager or Executive keeps their role and its activities. Roles are not removed. They are banned only from taking part as a Student.

**Who sees what**

- The public list shows the person's name and ban date.
- The Manager, Advisors and the banned person can see the full details.
- After a ban ends, it stays as history, but it is not visible to everyone.

### 6.7 AI Features

- Students can get AI insights on their own profile. The AI looks at their last 50 Codeforces solves and suggests improvements.
- Students can get topic suggestions to learn, based on their last 50 solves.
- Only the Student can request these for their own profile. Trainers and the Manager cannot request them for someone else.
- Each Student gets 2 requests per day, counting insights and topic suggestions together.
- Results are saved, so the Student can look back at them.
- More AI features will be added later.

### 6.8 Registration Forms

Any item that needs registration, such as a contest or a seminar, has a registration form.

- The form starts as a blank page. The person creating the item adds fields to it, in the style of a simple Google Form: text boxes, checkboxes and selections. It is not a full form builder yet.
- After the item is published, its form cannot be edited.
- A Student must have a handle for the contest's judge before registering for a contest (see 6.1).

### 6.9 Payments

Every contest is either free or paid. Both have a registration form.

**Free contest**

The Student registers and is registered at once. The system sends an in-app notification confirming the registration.

**Paid contest**

After registering, the Student's registration is unpaid until it is paid. The contest is created with one of three payment methods:

1. **Online.** Payment goes through the SSLCommerz gateway, which covers the common payment methods in Bangladesh, bKash included. A successful payment automatically changes the registration from unpaid to paid, and the system keeps a record of the payment (amount, method, time, transaction ID). If a payment fails or the Student abandons it, the registration stays unpaid for later review, and the Student can retry.
2. **Offline.** The contest has a payment date, an amount and a place, which Students see before they register. When the Student comes to pay, the Manager, an Advisor or a scoped Executive opens the registered list, takes the money and marks the Student as paid by hand. The record keeps who marked it. The payment deadline can be extended by the Manager, an Advisor or a scoped Executive.
3. **Hybrid.** A mix of both. Online payments mark the Student as paid automatically, and in-person payments are marked by hand. The system allows both at all times, and a Student who has already paid cannot pay again.

**Rules for all paid contests**

- A paid mark can be undone by the Manager, an Advisor or a scoped Executive. The logs remain.
- A Student who has not paid gets no contest password and does not appear in the standings. They stay unpaid, and are not cancelled, even after the contest starts.
- A Student who has paid cannot cancel their registration. An unpaid Student can.
- If a contest is cancelled, refunds are handled outside the system, by hand.
- The registered list is searchable by Student ID. It is seen by the Manager, Advisors and the scoped Executive.

### 6.10 History Page

A public page that anyone can see, including Visitors. It contains:

- The club's previous IUPC and ICPC history and ranks, with images from those contests.
- Club details.
- The current Manager, Advisors and Executives, with their email and phone number. Advisors also show their room number.

The Manager and Advisors add and edit the history. Past ICPC and IUPC contests come from the external contests: while a contest is upcoming or open for registration it is in the external contests list, and once it is done the Manager or an Advisor moves its entry to the History page by hand.

## 7. Notifications

Notifications are in-app and are generated by the system. People do not write them by hand. Each notification is READ or UNREAD, and notifications are kept forever.

- **Item-specific.** When anything changes in an item (a session, contest, seminar and so on), everyone registered for that item gets an in-app notification.
- **Personal.** Sent to one person for a ban, an unban, a mention, a received payment, a reminder before an event, a registration confirmation, or an approval or rejection for Intermediate or Advanced enrollment.

## 8. Announcements

Announcements have a title and a description written in Markdown, and they have no expiry date. They are given by permitted roles: Advisors, the Manager, and Executives who have been given permission (an Advisor or the Manager grants it). In-app announcements are visible to everyone, including Visitors.

Emails are sent by hand. System-generated emails are also available as an option. They are used to send things like contest passwords and rule books (more types will be added), and they are sent from a dedicated Google account that the Manager and Advisors have access to. Every email that is sent is logged.

System-generated emails use one standard template:

```
Dear User,

[message]

Regards,
The Grid
```

There are three kinds of announcement:

1. **Global in-app announcement.** Posted by an Advisor, the Manager or a permitted Executive.
2. **Global email announcement.** Posted by an Advisor or the Manager only. No Executive can send it. It sends an email to everyone registered.
3. **Item-specific email announcement.** Used for things like a contest password, important rules, or anything else relevant to the item. Sent by the Manager, an Advisor or a scoped Executive, to everyone registered for that item.

## 9. Personal Profile

- Every role has a profile. A person can edit their information except their email.
- Profiles are visible to Visitors, but only the public information: name, profile picture and Codeforces handle link.
- Contact details (email, phone number, and room number for Advisors) are shown only on the History page, for the Manager, Advisors and Executives. They are not part of the public profile.
- The remaining profile fields are not decided yet (see Open Items).

## 10. Permission Matrix

This table shows what each role can do by itself. A person who holds several roles gets the powers of each one, in that role's own panel. "Scoped" means only for the items the person has been scoped to. "Own session" means only the session they are assigned to.

| Action | Visitor | Student | Executive | Internal Trainer | External Trainer | Manager | Advisor |
|---|---|---|---|---|---|---|---|
| View public data (History, Hall of Fame, Hall of Shame list, global announcements, public profiles) | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Register for contests and seminars, enroll in sessions, use AI features | No | Yes (if not banned) | No | No | No | No | No |
| Edit own profile (except email) | No | Yes | Yes | Yes | Yes | Yes | Yes |
| View all details of all sessions (members, contest results) | No | No | No | No | Yes | Yes | Yes |
| Create a session | No | No | No | No | No | Yes | Yes |
| Edit a session, upload materials | No | No | Scoped | Own session | Own session | Yes | Yes |
| Edit or delete someone else's session upload | No | No | No | No | No | Yes | Yes |
| Create an internal contest (any type) | No | No | No | No | No | Yes | Yes |
| Create a Session Specific contest | No | No | No | Own session | Own session | Yes | Yes |
| Manage a contest (edit, see registrations, handle payments) | No | No | Scoped | No | No | Yes | Yes |
| Manage external contest entries | No | No | Scoped | No | No | Yes | Yes |
| Create a seminar | No | No | No | No | No | Yes | Yes |
| Edit a seminar, see its registrations | No | No | Scoped | No | No | Yes | Yes |
| Approve Intermediate or Advanced enrollment | No | No | Scoped | No | No | Yes | Yes |
| Mark a payment as paid, undo it, extend the offline payment deadline | No | No | Scoped | No | No | Yes | Yes |
| Scope Executives and Trainers to items | No | No | No | No | No | Yes | Yes |
| Invite, assign and remove Trainers | No | No | No | No | No | Yes | Yes |
| Add and remove Executives | No | No | No | No | No | No | Yes |
| Appoint and remove the Manager | No | No | No | No | No | No | Yes |
| Add and remove Advisors | No | No | No | No | No | No | Yes |
| Set the current semester, force-end a session | No | No | No | No | No | Yes | Yes |
| Add Hall of Fame entries | No | No | No | No | No | Yes | Yes |
| Add and edit History page entries | No | No | No | No | No | Yes | Yes |
| Ban and unban Students | No | No | No | No | No | Yes | Yes |
| View full ban details | No | Only their own | No | No | No | Yes | Yes |
| Post a global in-app announcement | No | No | Only if permitted | No | No | Yes | Yes |
| Send a global email announcement | No | No | No | No | No | Yes | Yes |
| Send an item-specific email announcement | No | No | Scoped | No | No | Yes | Yes |
| Grant an Executive the club-wide announcement permission | No | No | No | No | No | Yes | Yes |
| Delete club data or logs | No | No | No | No | No | No | No |

## 11. Enumerated Values

These are the fixed sets of values the data uses. Where the list says "including but not limited to", more values can be added later.

- **Gender:** MALE, FEMALE.
- **Role:** STUDENT, MANAGER, ADVISOR, EXECUTIVE, TRAINER. Every account is also a User.
- **Trainer type:** INTERNAL (a Student), EXTERNAL (an outside person).
- **Judge:** CODEFORCES, VJUDGE.
- **Contest category:** INTERNAL, EXTERNAL.
- **Internal contest type** (including but not limited to): WEEKLY, MONTHLY, BATTLE_OF_INTELLECTS, SELECTION, SESSION_SPECIFIC, LONG.
- **Fee type:** FREE, PAID.
- **Payment method** (paid contests only): ONLINE, OFFLINE, HYBRID.
- **Registration payment status** (paid contests only): UNPAID, PAID.
- **Registration status:** REGISTERED, CANCELLED, PAUSED (paused by a ban).
- **Payment record status:** SUCCESS, FAILED, UNDONE.
- **Session type:** BEGINNER, INTERMEDIATE, ADVANCED.
- **Session status:** ACTIVE, CLOSED.
- **Session enrollment status:** CONFIRMED (Beginner), PENDING, APPROVED, REJECTED, PAUSED (paused by a ban).
- **Session material kind:** DOCUMENT, CODE_SNIPPET, PROBLEM_LINK, OTHER.
- **Trainer invitation status:** PENDING, ACCEPTED, DECLINED, EXPIRED.
- **Scope target type** (including but not limited to): SESSION, CONTEST, SEMINAR.
- **Scope ending:** AUTOMATIC (ends when the event's time is up) or MANUAL (removed by hand).
- **Semester number:** 1 (Spring), 2 (Summer), 3 (Fall).
- **Ranking category:** TOP_SOLVER, TOP_CONTESTANT.
- **Ranking subcategory:** FRESHER, FEMALE, GENERAL.
- **Ban status:** ACTIVE, ENDED, LIFTED_EARLY.
- **AI request type:** INSIGHTS, TOPIC_SUGGESTION.
- **Announcement kind:** GLOBAL_IN_APP, GLOBAL_EMAIL, ITEM_EMAIL.
- **Notification kind:** ITEM_CHANGE, PERSONAL.
- **Personal notification type:** BAN, UNBAN, MENTION, PAYMENT_RECEIVED, EVENT_REMINDER, REGISTRATION_CONFIRMED, ENROLLMENT_APPROVED, ENROLLMENT_REJECTED.
- **Notification state:** READ, UNREAD.
- **Registration form field type:** TEXT_BOX, CHECKBOX, SELECTION.
- **Email type:** MANUAL, SYSTEM_GENERATED.
- **System email kind** (more will be added): CONTEST_PASSWORD, RULE_BOOK.
- **History entry type** (including but not limited to): ICPC, IUPC.
- **Audit action:** CREATE, UPDATE, DELETE.

## 12. Data Model

This section turns the rules above into entities, fields and relationships. Everything here comes from the earlier sections. Where something is not defined yet, it is listed in the Open Items.

### 12.1 Common Fields

Every item (contest, session, seminar, session material, Hall of Fame entry, announcement and so on) has:

- `id` (primary key)
- `description` (Markdown text, mandatory)
- `cover_photo` (image, optional; each section has a default image used when none is given)
- `created_by` (a user)
- `created_at`, `updated_at` (date and time)

Exceptions: Hall of Fame entries use the person's own picture and have no cover photo. User profiles use the profile picture.

### 12.2 Accounts and Roles

**users**
- `id` (primary key)
- `email` (unique, from the Google account, cannot be edited)
- `name`
- `gender` (mandatory: MALE or FEMALE)
- `phone_number` (shown on the History page for the Manager, Advisors and Executives)
- `profile_picture` (image; defaults to the Google account image)
- `created_at`

**student_profiles** (one per Student)
- `user_id` (primary key, foreign key to users)
- `student_id` (unique). The format is YYS: YY is the admission year and S is the admission semester (1, 2 or 3).
- `codeforces_handle` (optional)
- `vjudge_handle` (optional)
- Derived, not stored: admission year, admission semester, and whether the Student is a Fresher (their admission semester is the current semester or one of the previous two).

**external_trainer_profiles** (one per external Trainer; name and Gmail are in users)
- `user_id` (primary key, foreign key to users)
- `organization` (optional)
- `university_name` (optional)
- `codeforces_profile` (optional)

**advisor_profiles** (one per Advisor; Advisors are faculty members with a user record and no student profile)
- `user_id` (primary key, foreign key to users)
- `room_number` (shown on the History page)

**user_roles**
- `id` (primary key)
- `user_id` (foreign key to users)
- `role` (STUDENT, MANAGER, ADVISOR, EXECUTIVE, TRAINER)
- `trainer_type` (INTERNAL or EXTERNAL, only for role TRAINER)
- `assigned_by` (a user)
- `assigned_at`
- `removed_at` (empty while the role is active)

A removed Manager, Executive or internal Trainer keeps their STUDENT role.

**trainer_invitations**
- `id` (primary key)
- `invitee_user_id` (foreign key to users)
- `invited_by` (a user: the Manager or an Advisor)
- `status` (PENDING, ACCEPTED, DECLINED, EXPIRED)
- `invited_at`, `responded_at`
- `expires_at` (1 week after `invited_at`; the status becomes EXPIRED if the invitation is not accepted by then)

When an invitation is accepted, the Manager or an Advisor assigns the Trainer to a session. The assignment is a scope row (see below).

**scopes** (covers Executive scopes and Trainer session assignments)
- `id` (primary key)
- `user_id` (foreign key to users)
- `role` (EXECUTIVE or TRAINER)
- `target_type` (SESSION, CONTEST, SEMINAR and so on)
- `target_id` (the one item, per instance)
- `granted_by` (a user: the Manager or an Advisor)
- `granted_at`
- `expires_at` (optional; set when the scope ends automatically)
- `removed_at` (set when the scope is removed by hand)

One person can have several scopes. Two Trainers can have a scope on the same session.

**announcement_permissions** (the club-wide announcement permission for Executives)
- `id` (primary key)
- `user_id` (the Executive)
- `granted_by` (the Manager or an Advisor)
- `granted_at`, `revoked_at`

### 12.3 Semesters and Sessions

**semesters**
- `id` (primary key)
- `year`
- `semester_number` (1 Spring, 2 Summer, 3 Fall)
- `end_date`
- `is_current` (only one semester is current at a time)
- `set_by` (the Manager or an Advisor), `set_at`

**sessions** (plus the common fields)
- `semester_id` (foreign key to semesters)
- `type` (BEGINNER, INTERMEDIATE, ADVANCED)
- `name`
- `day_of_week` (the session repeats weekly)
- `time`
- `room`
- `syllabus`
- `status` (ACTIVE, CLOSED)
- `closed_at`, `closed_by` (set when closed with the force-end button; automatic closing happens on the semester's end date)

Trainers of a session are found through scopes (role TRAINER, target SESSION).

**session_enrollments**
- `id` (primary key)
- `session_id`, `student_id` (together unique)
- `status` (CONFIRMED, PENDING, APPROVED, REJECTED, PAUSED)
- `enrolled_at`
- `decided_by`, `decided_at` (for Intermediate and Advanced approval, based on the Selection contest standings)

**session_materials** (plus the common fields)
- `session_id`
- `uploaded_by` (a Trainer; only the uploader edits or deletes it, besides the Manager and Advisors)
- `kind` (DOCUMENT, CODE_SNIPPET, PROBLEM_LINK, OTHER)
- `title`
- `content` (a file, a link or text, depending on the kind)

### 12.4 Contests

**contests** (plus the common fields)
- `category` (INTERNAL, EXTERNAL)
- `title`

Internal contests only:
- `internal_type` (WEEKLY, MONTHLY, BATTLE_OF_INTELLECTS, SELECTION, SESSION_SPECIFIC, LONG)
- `session_id` (only for SESSION_SPECIFIC contests)
- `judge` (CODEFORCES, VJUDGE)
- `link`
- `password` (empty if the contest is not private)
- `start_time`, `end_time` (a Long contest runs 3 to 7 days)
- `registration_deadline`
- `fee_type` (FREE, PAID)
- `payment_method` (ONLINE, OFFLINE, HYBRID; only if PAID)
- `amount` (only if PAID)
- `offline_payment_date`, `offline_payment_place` (only for OFFLINE or HYBRID)
- `payment_deadline` (for offline payments; can be extended)
- `is_published` (the registration form is locked after publishing)

External contests only:
- `host_university`
- `contest_date`
- `links` (links to the organizer's websites)
- `standings_link`, `problemset_link`, `editorial_link` (added after the contest)

External contests have no registration.

**contest_standings** (internal contests; pulled automatically from the judge)
- `id` (primary key)
- `contest_id`, `student_id`
- `rank`
- `problems_solved`
- `penalty`
- `details` (per-problem results and times)
- `synced_at` (standings are synced when the contest ends)

Only Students who registered and, for paid contests, paid appear here.

### 12.5 Registration Forms, Registrations and Payments

**registration_forms**
- `id` (primary key)
- `item_type` (CONTEST, SEMINAR and so on), `item_id`
- `is_published` (the form cannot be edited after publishing)

**form_fields**
- `id` (primary key)
- `form_id`
- `label`
- `field_type` (TEXT_BOX, CHECKBOX, SELECTION)
- `options` (the choices, for checkbox and selection fields)
- `is_required`
- `position`

**registrations** (contests and seminars)
- `id` (primary key)
- `item_type`, `item_id`, `student_id` (together unique)
- `status` (REGISTERED, CANCELLED, PAUSED)
- `payment_status` (UNPAID, PAID; paid contests only)
- `registered_at`, `cancelled_at`

**registration_answers**
- `registration_id`, `field_id` (together unique)
- `value`

**payments**
- `id` (primary key)
- `registration_id`
- `amount`
- `method` (ONLINE, OFFLINE)
- `status` (SUCCESS, FAILED, UNDONE)
- `gateway` (SSLCommerz; online only)
- `transaction_id` (online only)
- `paid_at`
- `marked_by` (offline only: the person who marked it paid)
- `undone_by`, `undone_at` (when a paid mark is undone; the record and logs remain)

A failed or abandoned online payment keeps the registration UNPAID, and the Student can retry.

### 12.6 Seminars

**seminars** (plus the common fields; the cover photo is the announcement poster)
- `title`
- `start_time` (date and time)
- `room`
- `speaker` (text only, no profile)

Registrations for seminars use the registrations table.

### 12.7 Monthly Ranking, Hall of Fame and Hall of Shame

**monthly_rankings**
- `id` (primary key)
- `year`, `month` (together unique)
- `published_at` (published automatically on the first day of each month; old months are kept)

**ranking_entries**
- `id` (primary key)
- `monthly_ranking_id`
- `category` (TOP_SOLVER, TOP_CONTESTANT)
- `subcategory` (FRESHER, FEMALE, GENERAL)
- `position` (1 to 3)
- `student_id`
- `score` (the formulas are not defined yet)

**hall_of_fame_entries**
- `id` (primary key)
- `name`
- `codeforces_profile`
- `picture` (the person's own image)
- `description` (Markdown, mandatory; their achievements)
- `user_id` (optional; alumni do not need an account)
- `added_by` (the Manager or an Advisor), `created_at`

**bans**
- `id` (primary key)
- `student_id`
- `reason` (Markdown, mandatory)
- `evidence` (optional attachment)
- `start_date`
- `end_date` (mandatory; a ban always has a duration)
- `status` (ACTIVE, ENDED, LIFTED_EARLY)
- `created_by`, `lifted_by`, `lifted_at`

The public Hall of Shame list shows only the name and the ban date. The Manager, Advisors and the banned person see everything. After a ban ends it stays as history, but it is not visible to everyone.

### 12.8 AI Features

**ai_requests**
- `id` (primary key)
- `student_id`
- `type` (INSIGHTS, TOPIC_SUGGESTION)
- `requested_at`
- `result` (saved, so the Student can look back at it)

The input is always the Student's last 50 Codeforces solves. A Student gets 2 requests per day, counting both types together.

### 12.9 Notifications, Announcements and Mentions

**notifications** (in-app only, created by the system)
- `id` (primary key)
- `recipient_id`
- `kind` (ITEM_CHANGE, PERSONAL)
- `type` (for PERSONAL: BAN, UNBAN, MENTION, PAYMENT_RECEIVED, EVENT_REMINDER, REGISTRATION_CONFIRMED, ENROLLMENT_APPROVED, ENROLLMENT_REJECTED)
- `item_type`, `item_id` (the item the notification is about)
- `message`
- `read_state` (READ, UNREAD)
- `created_at`

Notifications are kept forever. An ITEM_CHANGE notification goes to everyone registered for the item whenever anything in it changes.

**announcements** (the Markdown text is the common description field)
- `id` (primary key)
- `title`
- `kind` (GLOBAL_IN_APP, GLOBAL_EMAIL, ITEM_EMAIL)
- `item_type`, `item_id` (only for ITEM_EMAIL)
- `created_by`, `created_at`

Announcements have no expiry date. Global in-app announcements are visible to everyone, including Visitors. An email announcement is sent to everyone registered (global) or everyone registered for the item (item-specific).

**sent_emails** (every email that is sent is logged)
- `id` (primary key)
- `email_type` (MANUAL, SYSTEM_GENERATED)
- `system_email_kind` (CONTEST_PASSWORD, RULE_BOOK and so on; only for SYSTEM_GENERATED)
- `announcement_id` (optional; the announcement the email belongs to)
- `item_type`, `item_id` (optional; the item the email is about)
- `recipient_id`, `recipient_email`
- `sent_by` (a user; empty for system-generated emails, which are sent from the dedicated Google account)
- `subject`, `body`
- `sent_at`

**mentions** (taken from the Markdown descriptions)
- `source_type`, `source_id` (where the @ was written)
- `mentioned_user_id`

Each mention creates a MENTION notification.

### 12.10 History Page

**history_entries** (plus the common fields; the cover photo can be used for the main image)
- `external_contest_id` (optional, foreign key to contests; set when the entry is a finished external contest)
- `entry_type` (ICPC, IUPC and so on)
- `title`
- `year`
- `results` (history and ranks, Markdown)

**history_images**
- `id` (primary key)
- `history_entry_id`
- `image`

**club_info** (one record: the club details shown on the History page)
- `id` (primary key)
- `description` (Markdown, mandatory)
- `updated_by`, `updated_at`

The current Manager, Advisors and Executives shown on the History page are read from user_roles. Their email, phone number and (for Advisors) room number come from users and advisor_profiles.

### 12.11 Audit Log

**audit_logs**
- `id` (primary key)
- `actor_id` (who did it)
- `action` (CREATE, UPDATE, DELETE)
- `entity_type`, `entity_id`
- `created_at` (when)
- `details` (what changed)

Reads are not logged. No role can delete logs, so the table is append-only.

### 12.12 Relationships

- A user has many roles (user_roles). A Student has one student_profile. An external Trainer has one external_trainer_profile.
- A user has many scopes. A scope points to one item (a session, contest, seminar and so on). An item can have many scoped people.
- A semester has many sessions.
- A session has many enrollments, many materials and many Trainers (through scopes). A Session Specific contest belongs to one session.
- A contest, or a seminar, has one registration form. The form has many fields. A form has many registrations, and each registration has many answers.
- A registration has many payments (for example one failed attempt and then one successful one).
- A contest has many standings rows.
- A monthly ranking has many ranking entries.
- A Student has many bans over time, and at most one active ban at a time.
- A Student has many AI requests.
- A user has many notifications.

### 12.13 Key Constraints

- `users.email` is unique. `student_profiles.student_id` is unique.
- At most one active Manager at a time. A new Manager can only be appointed after the old one is removed.
- At least one active Advisor at all times. The last Advisor cannot leave.
- A Manager cannot also hold the Executive role.
- A Student can register once per contest and once per seminar. A Student can enroll once per session.
- Only Students who are not banned can register or enroll.
- A Student needs a handle for the contest's judge before registering for that contest.
- A paid registration cannot be cancelled. An unpaid one can.
- Registration forms cannot be edited after the item is published.
- Executives cannot create contests. Trainers can create only Session Specific contests, only for their own session.
- A contest password is sent only to registered Students (only to those who have paid, in a paid contest).
- Every ban has an end date. A Student has at most one active ban at a time.
- Notifications are kept forever. Every email that is sent is logged.
- A Trainer invitation that is not accepted within 1 week becomes EXPIRED.
- A Student gets at most 2 AI requests per day.
- No role can delete club data or logs. Every create, update and delete is written to the audit log.

## 13. Open Items

**Values and formulas not defined yet**

- The formulas for Top Solver (difficulty weighting) and Top Contestant (what counts as the score).
- The remaining fields of the personal profile and which of them are public.

**Open features**

- Automatic free slot generation from trainer routines. This is a planned feature and is not defined yet.
- More AI features.
- Handle verification for Codeforces and Vjudge.
- More types of system-generated emails (contest passwords and rule books exist so far).

**Details to decide before the database is final**

- Phone number: whether it is mandatory, and for which roles (it is shown on the History page for the Manager, Advisors and Executives).
