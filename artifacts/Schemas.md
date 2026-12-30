# The Grid: API schemas (Pydantic)

Every request and response schema the API needs, grouped by module. The source is `artifacts/Requirement.md`, `artifacts/Database_Requirement.md` and the SQLAlchemy models in `app/models/`.

## Conventions

- **File layout.** Put one module in each file, `app/schemas/<module>.py`, matching the sections below. Enums are imported from `app/models/enums.py` and never redefined.
- **Naming.** A name ending in `Out` is sent by the server. Every other name is sent by the client: `XCreate` is a POST body, `XUpdate` is a PATCH body, and `XRequest` or `XRespond` is any other body. `XOut` is the full response, and `XPublicOut` is the trimmed response for Visitors and other roles that may not see everything. Nested pieces of a response end in `Out` too (`UserRefOut`, `StudentProfileOut`). `Page[T]` keeps its name, since it is always used as `Page[SomethingOut]`.
- **Fields the server sets are never in a request body:** `id`, `created_by`, `created_at`, `updated_at`, `granted_by`, `marked_by`, `decided_by`, `status` (unless the action is a status change), and similar. They come from the signed-in user and the clock.
- **Update schemas have every field optional.** Apply them with `model_dump(exclude_unset=True)`.
- **Out schemas** set `model_config = ConfigDict(from_attributes=True)` so they can be built from ORM objects.
- **`description` is mandatory Markdown** on every item that has one (`str`, `min_length=1`). `cover_photo` is always optional, and the client falls back to a default image for its section.
- **Times** are `datetime` with a time zone (UTC). Dates are `date`. Money is `Decimal`.
- **Uploads.** `cover_photo`, `picture`, `evidence` and `image` are URL strings. The file itself goes through the upload endpoint (section 17) first.
- `?` after a type means optional or nullable.

---

## 1. Shared

| Schema | Fields | Notes |
|---|---|---|
| `Page[T]` | `items: list[T]`, `total: int`, `page: int`, `size: int` | Generic paginated response for every list endpoint |
| `PageParams` | `page: int = 1` (≥ 1), `size: int = 20` (1–100), property `offset` | Query parameters. `offset = (page - 1) * size`, for the database query. Read it, and every filter that inherits from it, with `Annotated[X, Query()]`, not `Depends()`: with `Depends()`, an error from a `model_validator` escapes as a 500 instead of a 422. |
| `UserRefOut` | `id`, `name`, `profile_picture` | Embedded wherever a user is referenced (creator, trainer, marked by and so on) |
| `MessageOut` | `detail: str` | Plain success or failure body |
| `HttpUrlStr` (type) | `Annotated[HttpUrl, AfterValidator(str), PlainSerializer(str, return_type=str)]` | A checked URL kept as a plain `str`, so it saves straight into a `String` column. The serializer stops Pydantic's "expected HttpUrl" warning. `HttpUrl` adds a trailing slash to a bare domain. |
| `AwareFutureDatetime` (type) | `Annotated[AwareDatetime, AfterValidator(_in_future)]` | A time with a time zone that is later than now. `AwareDatetime` runs first, so `_in_future` always compares two times with time zones against `datetime.now(timezone.utc)`. Use it instead of `FutureDatetime`, which accepts a time without a time zone. |
| `Money` (type) | `Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]` | Matches the `NUMERIC(10, 2)` columns. Never use `float` for money. JSON sends it as a string (`"150.00"`) so JavaScript can't round it. |

## 2. Auth (Google sign-in, JWT)

Neither sign-in schema has an `email` field. The email is read from Google's verified ID token, so nobody can sign in as someone else by typing their email.

| Schema | Fields | Notes |
|---|---|---|
| `GoogleSignInRequest` | `id_token: str` | A returning user. The server verifies the token with Google. |
| `StudentRegisterRequest` | `id_token`, `name` (1–100), `gender: Gender`, `student_id: str`, `phone_number?` (≤ 20), `codeforces_handle?` (1–100), `vjudge_handle?` (1–100) | First sign-in of a Visitor. Creates a User, a StudentProfile and the STUDENT role. Strips whitespace from every string. `student_id` must match `^\d{2}[1-3]\d*$` (the YYS prefix; confirm the full ID format). |
| `TokenOut` | `access_token`, `refresh_token`, `token_type: Literal["bearer"]` | Returned by sign-in, register and refresh. Has no user: the client calls `GET /me` next. |
| `RefreshRequest` | `refresh_token: str` | Body for both `/auth/refresh` and `/auth/logout`. Only the token's hash is stored (`refresh_tokens.token_hash`). |
| `TokenPayload` | `sub: str` (user id), `exp: int` | Checks a decoded JWT on the server. Never sent over HTTP. `sub` is a string because PyJWT 2.10 and later reject a number. |

## 3. Users and profiles

| Schema | Fields | Notes |
|---|---|---|
| `UserPublicOut` | `id`, `name`, `profile_picture`, `codeforces_handle?` | All a Visitor may see (requirements §9). `codeforces_handle` is read from `user.student_profile.codeforces_handle` with `AliasPath`, and is `None` for users without a student profile. |
| `StudentProfileOut` | `student_id`, `codeforces_handle?`, `vjudge_handle?` | |
| `ExternalTrainerProfileOut` | `organization?`, `university_name?`, `codeforces_profile?` | |
| `AdvisorProfileOut` | `room_number?` | |
| `ActiveRoleOut` | `role: Role`, `trainer_type?: TrainerType` | One current role, nested in `UserOut` |
| `UserOut` | `id`, `email`, `name`, `gender`, `phone_number?`, `profile_picture`, `created_at`, `roles: list[ActiveRoleOut]`, `student_profile?`, `external_trainer_profile?`, `advisor_profile?` | Full view, for the user themselves and for the Manager and Advisors. `roles` is read from `user_roles`, and a `before` validator drops rows with `removed_at` set, so it lists current roles only. |
| `MeOut` | `UserOut` plus `is_banned: bool = False`, `has_announcement_permission: bool = False`, `active_scopes: list[ScopeOut] = []` | `GET /me`. The client uses it to decide which panels to show. The endpoint fills the extra fields with `model_copy(update=...)`. |
| `MeUpdate` | `name?` (1–100), `gender?`, `profile_picture?`, `phone_number?` (≤ 20), `codeforces_handle?` (1–100), `vjudge_handle?` (1–100), `organization?`, `university_name?`, `codeforces_profile?` (≤ 200 each), `room_number?` (≤ 50) | `PATCH /me`, applied with `exclude_unset=True`. There is no email field: the email can never change. `name`, `gender` and `profile_picture` can be left out, but `null` is rejected because their columns are NOT NULL. The other fields accept `null`, which clears them. The server rejects profile fields that don't match the user's roles, and handles must be unique. |

## 4. Roles, invitations, scopes and permissions

| Schema | Fields | Notes |
|---|---|---|
| `UserIdRequest` | `user_id: int` | Body for appointing a Manager, adding an Executive, adding an existing user as an Advisor, and granting announcement permission. The endpoint decides which. The server enforces: one Manager, Manager ≠ Executive, and the new Manager only after the old one is removed. |
| `UserRoleOut` | `id`, `user: UserRefOut`, `role: Role`, `trainer_type?: TrainerType`, `assigned_by?: UserRefOut`, `assigned_at`, `removed_at?` | Role lists and history. `assigned_by` is read from the `assigned_by_user` relationship, and is `None` for the seeded first Advisor. |
| `AdvisorCreate` | `email: EmailStr`, `name` (1–100), `gender`, `phone_number?` (≤ 20), `room_number?` (≤ 30) | An Advisor adds a new Advisor who has no account yet. Google sign-in then links by email. The endpoint must set a default `profile_picture` (the column is NOT NULL). |
| `InternalTrainerInvite` | `trainer_type: Literal["INTERNAL"]`, `user_id: int` | Invites an existing Student |
| `ExternalTrainerInvite` | `trainer_type: Literal["EXTERNAL"]`, `email: EmailStr`, `name` (1–100), `gender`, `organization?`, `university_name?`, `codeforces_profile?` (≤ 200 each) | Invites an outside person, who has no account yet. The endpoint creates the User with a default `profile_picture`. |
| `TrainerInvitationCreate` | `Annotated[InternalTrainerInvite \| ExternalTrainerInvite, Field(discriminator="trainer_type")]` | The body `POST /trainer-invitations` declares. `trainer_type` picks which schema checks the body. Use plain strings in the `Literal`s: `Literal[TrainerType.INTERNAL]` does not match the JSON string `"INTERNAL"`. |
| `TrainerInvitationOut` | `id`, `invitee: UserRefOut`, `invited_by: UserRefOut`, `status`, `invited_at`, `responded_at?`, `expires_at` | Read from the `invitee_user` and `invited_by_user` relationships. Expires after 1 week. |
| `TrainerInvitationRespond` | `accept: bool` | The invitee accepts or declines |
| `ScopeCreate` | `user_id`, `role: ScopeRole`, `target_type: ScopeTargetType`, `target_id`, `expires_at: AwareFutureDatetime \| None = None` | `expires_at` must stay optional: empty means the scope is removed by hand, which the requirements allow alongside automatic expiry (§3.5). When given, it must have a time zone and be in the future. A `model_validator` checks that a TRAINER scope targets a SESSION (assigning a Trainer to a session is a TRAINER scope on that SESSION). |
| `ScopeOut` | `id`, `user: UserRefOut`, `role`, `target_type`, `target_id`, `granted_by: UserRefOut`, `granted_at`, `expires_at?`, `removed_at?` | `granted_by` is read from the `granted_by_user` relationship |
| `AnnouncementPermissionOut` | `id`, `user: UserRefOut`, `granted_by: UserRefOut`, `granted_at`, `revoked_at?` | Granting uses `UserIdRequest`. `granted_by` is read from `granted_by_user`. |

## 5. Semesters

| Schema | Fields | Notes |
|---|---|---|
| `SemesterCreate` | `year: int` (2000–2200), `semester_number: int` (1–3), `end_date: FutureDate` | Setting a semester makes it current. Fresher status and session closing depend on it. `year` is the full year (2026, not 26); the fresher check compares `year % 100` with the ID's first two digits. The endpoint unsets the old current semester in the same transaction (only one row may have `is_current`), and returns 409 for a duplicate `(year, semester_number)`. |
| `SemesterUpdate` | `end_date: FutureDate` | Required: the end date is the only field that can change |
| `SemesterOut` | `id`, `year`, `semester_number`, `end_date`, `is_current`, `set_by: UserRefOut`, `set_at`, computed `name: str` | `set_by` is read from the `set_by_user` relationship. `name` is a `@computed_field`, such as `"Fall 2026"` (1 = Spring, 2 = Summer, 3 = Fall), and appears only in responses. |

## 6. Sessions

Import the time type as `from datetime import time as dt_time`. A field named `time` with a plain `time` import hides the type, and `time: time = None` then accepts `null`.

| Schema | Fields | Notes |
|---|---|---|
| `SessionCreate` | `type: SessionType`, `name` (1–200), `description` (Markdown), `cover_photo?`, `day_of_week: DayOfWeek`, `time: dt_time`, `room` (1–50), `syllabus` (Markdown) | Created in the current semester: the endpoint sets `semester_id`. Strips whitespace from every string. |
| `SessionUpdate` | every field of `SessionCreate`, optional | `cover_photo` accepts `null`, which removes it. The other fields can be left out, but `null` is rejected because their columns are NOT NULL. |
| `SessionListItemOut` | `id`, `name`, `type`, `cover_photo?`, `day_of_week`, `time`, `room`, `status`, `trainers: list[UserRefOut] = []` | A card in the session list. `trainers` has no relationship to read from: the endpoint fills it from the TRAINER scopes on this session with `model_copy(update=...)`. |
| `SessionOut` | `SessionListItemOut` plus `semester_id`, `description`, `syllabus`, `closed_at?`, `closed_by?: UserRefOut`, `created_by: UserRefOut`, `created_at`, `updated_at` | The full session page. Inherits from `SessionListItemOut`. `closed_by` and `created_by` are read from `closed_by_user` and `created_by_user`. |
| `SessionEnrollmentOut` | `id`, `session_id`, `session_name`, `student: UserRefOut`, `student_id: str`, `status`, `enrolled_at`, `decided_by?: UserRefOut`, `decided_at?` | Enrolling has no body. Beginner sessions → CONFIRMED, others → PENDING. Banned Students can't enroll, and closed sessions take no enrollments. `student_id` is the university ID (`"221045"`), read with `AliasPath("student", "student_profile", "student_id")`, not the `student_id` column, which is a user id. `decided_by` is read from `decided_by_user`. |
| `EnrollmentDecision` | `approve: bool` | Intermediate and Advanced sessions, decided by the Manager, an Advisor or a scoped Executive |
| `SessionMaterialCreate` | `kind: SessionMaterialKind`, `title` (1–200), `content` (URL, code or text), `description`, `cover_photo?` | Trainers, for their own session. A `model_validator` requires a PROBLEM_LINK's `content` to start with `http://` or `https://`. |
| `SessionMaterialUpdate` | `title?`, `content?`, `description?`, `cover_photo?` | Only the uploader. There is no `kind`: to change it, delete the material and add a new one. Since the schema can't see the kind, the endpoint re-checks the URL rule when a PROBLEM_LINK's `content` changes. |
| `SessionMaterialOut` | `id`, `session_id`, `kind`, `title`, `content`, `description`, `cover_photo?`, `created_by: UserRefOut`, `created_at`, `updated_at` | `created_by` is read from `created_by_user` |

Force-ending a session needs no body (`POST /sessions/{id}/close`). Visibility is applied when querying: an internal Trainer sees only their own session, and an external Trainer sees all sessions (§3.6).

## 7. Contests

The `contests` table holds both kinds. Use a **discriminated union on `category`** so each kind validates its own required fields.

| Schema | Fields | Notes |
|---|---|---|
| `InternalContestCreate` | `category: Literal["INTERNAL"]`, `title` (1–200), `description`, `cover_photo?`, `internal_type: InternalContestType`, `session_id?`, `judge: ContestJudge`, `link: HttpUrlStr`, `password?` (1–100), `start_time`, `end_time`, `registration_deadline` (all `AwareDatetime`), `fee_type: ContestFeeType`, `payment_method?`, `amount?: Money`, `offline_payment_date?: date`, `offline_payment_place?` (1–200), `payment_deadline?: AwareDatetime`, `registration_form: RegistrationFormCreate` | One `model_validator` enforces the rules: `end_time > start_time`; `registration_deadline ≤ start_time`; `session_id` is required for SESSION_SPECIFIC and not allowed otherwise; a FREE contest has no payment fields; a PAID one needs `payment_method` and `amount`; OFFLINE and HYBRID need the offline date, place and deadline; ONLINE has no offline fields. Trainers may only create SESSION_SPECIFIC contests, for their own session (checked by the endpoint). `registration_form` is required, because every contest has a form (§6.9); send `{"fields": []}` for no custom questions. |
| `ExternalContestCreate` | `category: Literal["EXTERNAL"]`, `title` (1–200), `description`, `cover_photo?`, `host_university` (1–200), `contest_date: date`, `links: list[LinkItem]` (at least 1) | No registration. At least one link, usually the organizer's website. |
| `ContestCreate` | `Annotated[InternalContestCreate \| ExternalContestCreate, Field(discriminator="category")]` | The body `POST /contests` declares. `category` picks which schema checks the body. |
| `LinkItem` | `label` (1–100), `url: HttpUrlStr` | Used in requests and responses. Save with `[l.model_dump() for l in body.links]` so the JSON column gets plain dictionaries. |
| `InternalContestUpdate` | `title?`, `description?`, `judge?`, `link?`, `start_time?`, `end_time?`, `registration_deadline?`, `cover_photo?`, `password?`, `amount?`, `offline_payment_date?`, `offline_payment_place?` | `fee_type`, `payment_method`, `internal_type` and `session_id` are fixed at creation, and `payment_deadline` has its own endpoint. `cover_photo`, `password`, `amount` and the offline fields accept `null`; the others reject it. The schema can't compare new times with the stored ones, so the endpoint merges the changes into the current values and re-checks them with `InternalContestCreate.model_validate(merged)`. Changing anything notifies registered Students. |
| `PaymentDeadlineExtend` | `payment_deadline: AwareFutureDatetime` | Manager, Advisor or scoped Executive. The endpoint also checks that the new deadline is later than the current one. |
| `ExternalContestUpdate` | every external field optional, plus `standings_link?`, `problemset_link?`, `editorial_link?` (all `HttpUrlStr`) | The result links are added after the contest. `cover_photo` and the three result links accept `null`. |
| `ContestListItemOut` | `id`, `category`, `title`, `cover_photo?`, `internal_type?`, `judge?`, `start_time?`, `contest_date?`, `fee_type?`, `host_university?`, `is_published?` | A card in the contest list. `is_published` lets staff tell drafts apart. Internal-only fields are `null` for external contests and the other way round; the client checks `category`. |
| `ContestOut` | `ContestListItemOut` plus `description`, `session_id?`, `link?`, `end_time?`, `registration_deadline?`, `payment_method?`, `amount?: Decimal`, `offline_payment_date?`, `offline_payment_place?`, `payment_deadline?`, `links?: list[LinkItem]`, `standings_link?`, `problemset_link?`, `editorial_link?`, `created_by: UserRefOut`, `created_at`, `updated_at`, `registration_count: int = 0`, `my_registration?: RegistrationOut` | The public contest page, one shape for both kinds. It has **no `password` field**, so the password can't leak even when an endpoint returns a database row. `created_by` is read from `created_by_user`. The endpoint fills `registration_count`, and fills `my_registration` with the signed-in Student's registration (`null` for Visitors and Students who haven't registered), which the client uses to show a Register or Cancel button. |
| `ContestAdminOut` | `ContestOut` plus `password?` | Only for the Manager, Advisors and the scoped Executive or Trainer. The endpoint chooses between this and `ContestOut` based on who is asking. |
| `ContestStandingOut` | `rank`, `student: UserRefOut`, `handle?: str`, `problems_solved`, `penalty`, `details?` (per-problem JSON), `synced_at` | Pulled from the judge. Students who have not paid for a paid contest are left out. The endpoint fills `handle` with the Student's handle for the contest's judge. |

## 8. Registration forms and registrations

| Schema | Fields | Notes |
|---|---|---|
Field types (an open item) are assumed to work like this: TEXT_BOX takes free text, CHECKBOX is a single tick box answered `"true"` or `"false"` (for example "I agree to the rules"), and SELECTION means picking one of its options. If CHECKBOX should mean "tick several options", it needs options too.

| Schema | Fields | Notes |
|---|---|---|
| `FormFieldCreate` | `label` (1–200), `field_type: FormFieldType`, `options?: list[str]` (each 1–100), `is_required: bool = False` | No `position`: the endpoint sets it from the field's place in the list (`enumerate(body.fields)`), so there are no gaps or duplicates. A `model_validator` checks that a SELECTION field has at least 2 unique options and that other types have none. The fixed fields are still an open item. |
| `RegistrationFormCreate` | `fields: list[FormFieldCreate] = []` (at most 30) | Nested in the contest or seminar create, and also used to replace the fields before publishing (there is no separate update schema). The endpoint rejects a replacement once `is_published` is true (§6.8). Labels must be unique, ignoring case. |
| `FormFieldOut` | `id`, `label`, `field_type`, `options?`, `is_required`, `position` | |
| `RegistrationFormOut` | `id`, `item_type`, `item_id`, `is_published`, `fields: list[FormFieldOut]` | `fields` comes sorted by `position`, because the model's relationship orders them |
| `RegistrationAnswerCreate` | `field_id: int`, `value?: str` (≤ 2000) | One answer, nested in `RegistrationCreate` |
| `RegistrationCreate` | `answers: list[RegistrationAnswerCreate] = []` | The item comes from the URL and the Student from the sign-in. The schema checks that no field is answered twice. The endpoint checks the answers against the stored form: every `field_id` belongs to this form, required fields are filled, a SELECTION value is one of its options, and a CHECKBOX value is `"true"` or `"false"`. It also checks that the user is a Student, isn't banned, registers before the deadline, hasn't already registered, and has a handle for the contest's judge (§6.1). |
| `RegistrationOut` | `id`, `item_type`, `item_id`, `status`, `payment_status?`, `registered_at`, `cancelled_at?` | The Student's own view. `payment_status` is `null` for free contests and seminars. |
| `RegistrationAnswerOut` | `field_id`, `label`, `field_type`, `value?` | `label` and `field_type` are read from the related field, as with `AliasPath("field", "label")`, so the list shows the question text and a tick box as Yes or No |
| `RegistrationAdminOut` | `RegistrationOut` plus `student: UserRefOut`, `student_id: str`, `answers: list[RegistrationAnswerOut]`, `payments: list[PaymentOut]` | One row of the registered list, for the Manager, Advisors and the scoped Executive. `student_id` is the university ID, read with `AliasPath("student", "student_profile", "student_id")`. `payments` lists every payment for the registration, including undone ones. |
| `RegistrationFilter` | `PageParams` plus `student_id?` (≤ 20), `status?`, `payment_status?` | Query parameters, read with `Annotated[RegistrationFilter, Query()]`. Inherits `page`, `size` and `offset` from `PageParams`. Searchable by `student_id` (§6.9). |

Cancelling needs no body. The server rejects it if the registration is paid.

## 9. Payments (SSLCommerz, offline and hybrid)

| Schema | Fields | Notes |
|---|---|---|
ONLINE payments go through SSLCommerz; OFFLINE ones are marked by hand; HYBRID contests allow both. A registration that is already paid can't pay again.

| Schema | Fields | Notes |
|---|---|---|
| `PaymentInitOut` | `gateway_url: str`, `transaction_id: str` | Response to `POST /registrations/{id}/pay`, which starts an online payment: the client sends the browser to `gateway_url`. The server rejects it if the registration is already paid. Starting the SSLCommerz session is a call from the server to SSLCommerz; that request and its reply are not part of this API. |
| `SSLCommerzCallback` | `tran_id` (1–100), `status: str`, `val_id?`, `amount?: Decimal`, `currency?`, `card_type?`, `bank_tran_id?` | Sent by SSLCommerz, not the client, as **form data** to the IPN and redirect URLs. Read it with `Annotated[SSLCommerzCallback, Form()]`; JSON is rejected. Unknown fields (`verify_sign`, `store_amount` and so on) are ignored, and a failed payment sends only `tran_id` and `status`. Anyone can post to this URL, so the endpoint must: (1) re-validate `val_id` with SSLCommerz's validation API and trust only its answer; (2) check that the validated `tran_id` and `amount` match the payment it started; (3) do nothing if the `tran_id` was already processed, because the IPN can arrive more than once. **Check the field names against the current SSLCommerz docs** and test in their sandbox: a misspelled field silently becomes `None`. |
| `PaymentOut` | `id`, `registration_id`, `amount: Decimal`, `method`, `status`, `gateway?`, `transaction_id?`, `paid_at?`, `marked_by?: UserRefOut`, `undone_by?: UserRefOut`, `undone_at?` | One schema for both methods: online payments set `gateway` and `transaction_id`, offline ones set `marked_by` (§6.9). `marked_by` and `undone_by` are read from `marked_by_user` and `undone_by_user`. |

Marking an offline payment needs no body: `POST /registrations/{id}/payments/offline`. The amount comes from the contest and `marked_by` from the signed-in user. Undoing a payment (`POST /payments/{id}/undo`) also needs no body; the row is kept with status UNDONE, because logs are never deleted.

Suggested model change: make `payments.transaction_id` unique, so the database itself stops the same transaction being recorded twice.

## 10. Seminars

| Schema | Fields | Notes |
|---|---|---|
| `SeminarCreate` | `title` (1–200), `description`, `cover_photo?` (or the announcement poster), `start_time: AwareFutureDatetime`, `room` (1–50), `speaker` (plain text, 1–2000), `registration_form: RegistrationFormCreate` | Created by the Manager or an Advisor. No seat limit and no deadline: registration stays open until `start_time` (§6.3). `registration_form` is required; send `{"fields": []}` for no questions. |
| `SeminarUpdate` | `title?`, `description?`, `start_time?: AwareFutureDatetime`, `room?`, `speaker?`, `cover_photo?` | The Manager, Advisors, or an Executive scoped to this seminar. No `registration_form`: it can't change after publishing (§6.8). `start_time` can be left out, but when sent it must be a future time with a time zone, so a seminar can be moved later but not into the past. `cover_photo` accepts `null`; the other fields reject it. Changing anything notifies everyone registered (§7). |
| `SeminarListItemOut` | `id`, `title`, `cover_photo?`, `start_time`, `room` | A card in the seminar list |
| `SeminarOut` | `SeminarListItemOut` plus `description`, `speaker`, `created_by: UserRefOut`, `created_at`, `updated_at`, `registration_count: int = 0`, `my_registration?: RegistrationOut` | The full seminar page. Inherits from `SeminarListItemOut`. `created_by` is read from `created_by_user`. The endpoint fills `registration_count` and the signed-in Student's `my_registration`. |

Registrations reuse section 8. The endpoint accepts them only before `start_time`, and only from Students who aren't banned. Cancelling is always allowed before the start: seminars are free, so there is no paid-cannot-cancel rule.

## 11. Monthly ranking

| Schema | Fields | Notes |
|---|---|---|
| `RankingEntryOut` | `category`, `subcategory`, `position` (1–3), `student: UserPublicOut`, `score: Decimal` | `student` uses the public profile, not `UserRefOut`: the ranking is public, and `UserPublicOut` adds the Codeforces handle so the page can link to each winner. `score` stays opaque until the formulas are defined. |
| `MonthlyRankingListItemOut` | `id`, `year`, `month`, `published_at`, computed `name: str` | One month in the history list. `name` is a `@computed_field` using `calendar.month_name`, such as `"November 2026"`. |
| `MonthlyRankingOut` | `MonthlyRankingListItemOut` plus `entries: list[RankingEntryOut]` | One month's full ranking, up to 18 entries (2 categories × 3 subcategories × top 3). Inherits from `MonthlyRankingListItemOut`. The `entries` relationship has no `order_by`, so a `before` validator sorts them by category, then subcategory (both in the order the values are written in `enums.py`), then position. The client groups them for display. |

Generated by a scheduled job on the first day of each month, so there are no request schemas. Endpoints: `GET /rankings` (`Page[MonthlyRankingListItemOut]`, newest first), `GET /rankings/latest` and `GET /rankings/{year}/{month}` (`MonthlyRankingOut`). Load the entries, their students and the students' profiles in one query with chained `selectinload`, or each entry triggers extra queries. The subcategory rules (§6.4: a Fresher or Female who makes General appears only there; a female Fresher who misses General goes to Fresher; banned students and students without a handle aren't ranked) belong in the job, not the schemas.

## 12. Hall of Fame

| Schema | Fields | Notes |
|---|---|---|
| `HallOfFameCreate` | `name` (1–100), `codeforces_profile: HttpUrlStr`, `picture` (uploaded URL), `description` (Markdown achievements), `user_id?: int` | Manager or Advisor. `codeforces_profile` is the full profile URL (`https://codeforces.com/profile/tourist`); a bare handle is rejected. `user_id` is optional because alumni may have no account; the endpoint checks the user exists, so a bad id gives 404, not a foreign-key 500. There is no cover photo: the entry uses the person's own picture. |
| `HallOfFameUpdate` | `name?`, `codeforces_profile?`, `picture?`, `description?`, `user_id?` | `user_id` accepts `null`, which unlinks the account. The other fields can be left out, but `null` is rejected because their columns are NOT NULL. |
| `HallOfFameOut` | `id`, `name`, `codeforces_profile`, `picture`, `description`, `user_id?`, `added_by: UserRefOut`, `created_at` | Public. One schema for list and detail: the page shows every field of every entry, and there are only a few dozen. `added_by` is read from `added_by_user`; `user_id` lets the client link to the profile page. |

Whether entries can be deleted is not decided: §5 says no role can delete club data, so confirm before adding `DELETE /hall-of-fame/{id}`.

## 13. Hall of Shame (bans)

| Schema | Fields | Notes |
|---|---|---|
The ban dates are `Date` columns, so the schema uses `date` and `FutureDate`, not the date-time types: a calendar day has no time zone, and converting a time-zoned value back to a date could shift it by a day.

| Schema | Fields | Notes |
|---|---|---|
| `BanCreate` | `student_id: int` (user id), `reason` (Markdown, required), `evidence?` (uploaded URL), `start_date: date`, `end_date: FutureDate` | `end_date` is required, so bans are never permanent. A `model_validator` checks `end_date >= start_date`, the same rule as the database's check constraint. `FutureDate` rejects today, so the shortest ban lasts until tomorrow. The endpoint checks that the user has the STUDENT role, and returns 409 if they already have an active ban (the `uq_bans_one_active_per_student` index). |
| `BanPublicOut` | `id`, `student_name: str`, `start_date` | The public list, active bans only (§6.6). `student_name` is read with `AliasPath("student", "name")` instead of nesting a user, so the public gets only the name and date, not even the picture or handle. `id` is there for React's list keys. |
| `BanOut` | `id`, `student: UserRefOut`, `reason`, `evidence?`, `start_date`, `end_date`, `status`, `created_by: UserRefOut`, `lifted_by?: UserRefOut`, `lifted_at?` | For the Manager, Advisors and the banned person. `created_by` and `lifted_by` are read from `created_by_user` and `lifted_by_user`. |

Lifting a ban early (`POST /bans/{id}/lift`) needs no body: it sets status LIFTED_EARLY, `lifted_by` and `lifted_at`. `status` must also move to ENDED once `end_date` passes, through a daily job or a check when reading. Ended bans stay as history but leave the public list. Banning and unbanning notify the Student, pause their registrations and enrollments and remove them from the ranking, but keep their roles (§6.6).

## 14. AI features

| Schema | Fields | Notes |
|---|---|---|
| `AIRequestCreate` | `type: AIRequestType` | Only for the signed-in Student's own profile. Limit: 2 per day across both types. |
| `AIRequestOut` | `id`, `type`, `requested_at`, `result` (Markdown) | The saved history |
| `AIQuotaOut` | `used_today: int`, `limit: int = 2`, `resets_at: datetime` | |

## 15. Notifications

| Schema | Fields | Notes |
|---|---|---|
| `NotificationOut` | `id`, `kind`, `type?`, `item_type?`, `item_id?`, `message`, `read_state`, `created_at` | `GET /me/notifications` as `Page[NotificationOut]`, newest first. `type` is set for PERSONAL notifications (BAN, MENTION, ENROLLMENT_APPROVED, ...). `item_type` + `item_id` tell the client what to open when the notification is clicked. |
| `NotificationMarkReadRequest` | `ids: list[int]` (1–100) | `POST /me/notifications/read`. Marking all is a separate endpoint, `POST /me/notifications/read-all`, with no body, so each body has exactly one meaning. Ids that don't exist or belong to someone else are skipped silently. |
| `UnreadCountOut` | `count: int` | `GET /me/notifications/unread-count`, for the bell badge |

The system generates notifications, so there are no create schemas. Every query, including mark-read, filters by `recipient_id == current_user.id`, so nobody can read or mark another user's notifications by guessing ids. The unread count runs on almost every page load: add an index on `(recipient_id, read_state)` in a migration.

## 16. Announcements and emails

| Schema | Fields | Notes |
|---|---|---|
| `AnnouncementCreate` | `kind: AnnouncementKind`, `title` (1–200), `description` (Markdown, @mentions), `cover_photo?`, `item_type?: EmailItemType`, `item_id?` | A `model_validator` requires both `item_type` and `item_id` for ITEM_EMAIL and forbids either one otherwise. A validator fits better than a discriminated union here, because the kinds differ in only two fields. The endpoint checks who may post: GLOBAL_IN_APP needs an Advisor, the Manager or an Executive with announcement permission; GLOBAL_EMAIL needs an Advisor or the Manager; ITEM_EMAIL needs the Manager, an Advisor or the Executive scoped to that item. @mentions are parsed, saved and notified. |
| `AnnouncementOut` | `id`, the fields of `AnnouncementCreate`, `created_by: UserRefOut`, `created_at` | The public list shows GLOBAL_IN_APP only, with no sign-in. `created_by` is read from `created_by_user`. |
| `SentEmailOut` | `id`, `email_type`, `system_email_kind?`, `announcement_id?`, `item_type?`, `item_id?`, `recipient_email`, `sent_by?: UserRefOut`, `subject`, `sent_at` | One row of the email log, read-only. No `body`: bodies can be long, and the contest-password email's body holds the password. `sent_by` is read from `sent_by_user` and is `null` for system emails. |
| `SentEmailDetailOut` | `SentEmailOut` plus `body` | One email opened from the log. Manager and Advisors only, because of the password emails. |

GLOBAL_EMAIL goes to every registered user; ITEM_EMAIL goes to everyone registered for the item, and for a paid contest only to those who have paid (§6.1). Log one `sent_emails` row per recipient. There is no update schema: the requirements don't mention editing announcements, and an email can't be unsent.

## 17. History page, club info and uploads

| Schema | Fields | Notes |
|---|---|---|
| `HistoryEntryCreate` | `entry_type: HistoryEntryType`, `title` (1–200), `year` (1990–2200), `results?` (Markdown ranks), `description`, `cover_photo?`, `external_contest_id?`, `images: list[ImageUrl] = []` (at most 50) | Manager or Advisor. `ImageUrl` is a local alias, `Annotated[str, Field(min_length=1)]`. Moving a finished external ICPC or IUPC contest here sets `external_contest_id`; the endpoint checks it is EXTERNAL and finished, and returns 409 if it was already moved (unique constraint). |
| `HistoryEntryUpdate` | `entry_type?`, `title?`, `year?`, `description?`, `images?`, `results?`, `cover_photo?` | No `external_contest_id`: the link is set once, at the move. `images` replaces the whole list (`[]` removes them all; leave it out to keep them). `results` and `cover_photo` accept `null`; the others reject it. |
| `HistoryImageOut` | `id`, `image` | |
| `HistoryEntryOut` | `id`, `entry_type`, `title`, `year`, `results?`, `description`, `cover_photo?`, `external_contest_id?`, `images: list[HistoryImageOut]`, `created_by: UserRefOut`, `created_at`, `updated_at` | Public. Sorted newest first by `year`. `created_by` is read from `created_by_user`. |
| `ClubInfoUpdate` | `description` (Markdown) | `PUT /club-info`, Manager or Advisor. A single row (the check constraint keeps `id = 1`): the first call creates it, later calls update it. |
| `ClubInfoOut` | `description`, `updated_by: UserRefOut`, `updated_at` | `updated_by` is read from `updated_by_user` |
| `CommitteeMemberOut` | `user: UserPublicOut`, `role: Role`, `email`, `phone_number?`, `room_number?` | The current Manager, Advisors and Executives (`removed_at is null`), ordered Advisors → Manager → Executives. Not built from one row, so no `from_attributes`: the endpoint passes the fields as keyword arguments. Contact details sit next to the public profile, so they are public only here (§6.10, §9). |
| `HistoryPageOut` | `club_info: ClubInfoOut \| None`, `committee: list[CommitteeMemberOut]`, `entries: list[HistoryEntryOut]` | `GET /history`: the whole public page in one call. `club_info` is `null` until it is written the first time. |
| `UploadOut` | `url: str` | From `POST /uploads`. The input is a FastAPI `UploadFile`, so it has no schema. Check the file type (images and PDFs) and size on the server. |

## 18. Mentions and audit log

| Schema | Fields | Notes |
|---|---|---|
| `MentionSearchItemOut` | `id`, `name`, `profile_picture`, `student_id?` | `GET /mentions/search?q=...` (a plain `Query(min_length=2)` parameter, no schema) for the @-autocomplete in the Markdown editor. `student_id` is read with `AliasPath("student_profile", "student_id")`, so two Students with the same name can be told apart; it is `null` for Advisors and external Trainers. Mentions themselves are parsed from descriptions on the server, saved to `mentions` and notified, and have no schema. The editor writes a mention as `@[Name](user_id)`, such as `@[Ann Lee](12)`. |
| `AuditLogOut` | `id`, `actor: UserRefOut`, `action: AuditAction`, `entity_type`, `entity_id`, `details?: dict \| list`, `created_at` | Read-only: written by the server on every create, update and delete, and never deleted (§5). `details` holds what changed, as JSON. |
| `AuditLogFilter` | `PageParams` plus `actor_id?`, `entity_type?` (≤ 50), `entity_id?`, `action?`, `since?: AwareDatetime`, `until?: AwareDatetime` | Query parameters, read with `Annotated[AuditLogFilter, Query()]`. `since` and `until` replace the planned `from` and `to`, because `from` is a Python keyword. A `model_validator` checks `since < until`. Who may read the log is not specified; Advisors and the Manager is the safe default. |

---

## Open items that affect schemas

- **Registration form fixed fields and field types.** `FormFieldType` has only TEXT_BOX, CHECKBOX and SELECTION for now.
- **Profile fields** beyond the current ones, and which of them are public. This affects `UserPublicOut` and `MeUpdate`.
- **Whether `phone_number` is mandatory, and for which roles.** It is optional everywhere above.
- **The full student ID format.** Only the YYS prefix is checked.
- **Ranking formulas.** `score` is opaque until they are defined.
- **Handle verification.** It would add verification fields to `StudentProfileOut`.
