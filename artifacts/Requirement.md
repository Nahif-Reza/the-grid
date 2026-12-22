# The Grid: A Competitive Programming Club Management System for IUBAT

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
- Gender (mandatory for everyone)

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

- Can only add, edit and delete things they are scoped to, such as a particular session, contest, seminar or meeting.
- Cannot create a contest from scratch. The Manager or an Advisor creates it and then scopes the Executive to it.
- Added and removed by an Advisor.
- Scoped by the Manager or an Advisor, per instance (for example "Contest #5", not "all contests").
- Can hold several scopes at once.
- A scope can expire automatically when the event's time is up, or be removed manually. The person scoping chooses, and both options are available.
- An Executive scoped to a paid contest can collect offline payments for it (see 6.9).
- A removed Executive becomes a normal Student.

### 3.6 Trainer

Either a Student (internal) or an outside person (external).

- Is invited by the Manager or an Advisor. When the invitation is accepted, the Manager or an Advisor assigns them to a session. Being assigned to a session is the same as being scoped to it.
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

Sessions repeat weekly until the semester ends. The system does not track attendance.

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

- The person creating the item customizes the form's fields, in the style of a simple Google Form. It is not a full form builder yet.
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

## 7. Notifications

Notifications are in-app and are generated by the system. People do not write them by hand.

- **Item-specific.** When anything changes in an item (a session, contest, seminar and so on), everyone registered for that item gets an in-app notification.
- **Personal.** Sent to one person for a ban, an unban, a mention, a received payment, a reminder before an event, a registration confirmation, or an approval or rejection for Intermediate or Advanced enrollment.

## 8. Announcements

Announcements are written in Markdown. They are given by permitted roles: Advisors, the Manager, and Executives who have been given permission (an Advisor or the Manager grants it). In-app announcements are visible to everyone, including Visitors.

Emails are sent by hand. System-generated emails are also available as an option, such as the contest password email.

There are three kinds of announcement:

1. **Global in-app announcement.** Posted by an Advisor, the Manager or a permitted Executive.
2. **Global email announcement.** Posted by an Advisor or the Manager only. No Executive can send it. It sends an email to everyone registered.
3. **Item-specific email announcement.** Used for things like a contest password, important rules, or anything else relevant to the item. Sent by the Manager, an Advisor or a scoped Executive, to everyone registered for that item.

## 9. Personal Profile

- Every role has a profile. A person can edit their information except their email.
- Profiles are visible to Visitors, but only the public information: name, profile picture and Codeforces handle link.
- The remaining profile fields are not decided yet (see Open Items).

## 10. Open Items

- The formulas for Top Solver (difficulty weighting) and Top Contestant (what counts as the score).
- The remaining fields of the personal profile and which of them are public.
- More AI features.
- The fixed fields of a registration form, and the field types available when customizing one.
- Handle verification for Codeforces and Vjudge.