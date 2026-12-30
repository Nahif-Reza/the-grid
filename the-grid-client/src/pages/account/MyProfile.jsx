import { useState } from 'react'
import { Navigate, useOutletContext } from 'react-router'
import { api } from '../../api'

const ROLES = {
  STUDENT: 'Student',
  ADVISOR: 'Advisor',
  MANAGER: 'Manager',
  EXECUTIVE: 'Executive',
  TRAINER: 'Trainer',
}

export default function MyProfile() {
  const { me, reloadMe } = useOutletContext()
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [error, setError] = useState('')

  if (!me) return <Navigate to="/sign-in?next=/me" replace />

  const { student_profile: student, external_trainer_profile: trainer, advisor_profile: advisor } = me
  // The server refuses the fields of a profile the user doesn't have.
  const optionalFields = [
    { name: 'phone_number', label: 'Phone number', value: me.phone_number, max: 20, type: 'tel' },
    ...(student
      ? [
          { name: 'codeforces_handle', label: 'Codeforces handle', value: student.codeforces_handle, max: 100 },
          { name: 'vjudge_handle', label: 'Vjudge handle', value: student.vjudge_handle, max: 100 },
        ]
      : []),
    ...(trainer
      ? [
          { name: 'organization', label: 'Organization', value: trainer.organization, max: 200 },
          { name: 'university_name', label: 'University', value: trainer.university_name, max: 200 },
          { name: 'codeforces_profile', label: 'Codeforces profile', value: trainer.codeforces_profile, max: 200 },
        ]
      : []),
    ...(advisor ? [{ name: 'room_number', label: 'Room number', value: advisor.room_number, max: 50 }] : []),
  ]

  async function handleSubmit(e) {
    e.preventDefault()
    const { elements } = e.currentTarget
    const changes = { name: elements.name.value, gender: elements.gender.value }
    for (const { name } of optionalFields) changes[name] = elements[name].value.trim() || null
    const picture = elements.picture.files[0]

    setSaving(true)
    setSaved(false)
    setError('')
    try {
      if (picture) {
        // The server also takes PDFs, for other pages.
        if (!picture.type.startsWith('image/')) throw new Error('The picture must be an image.')
        const body = new FormData()
        body.append('file', picture)
        changes.profile_picture = (await api('POST', '/uploads', body)).url
      }
      await api('PATCH', '/me', changes)
      elements.picture.value = '' // or the next save would upload it again
      await reloadMe()
      setSaved(true)
    } catch (err) {
      setError(err.message)
    }
    setSaving(false)
  }

  return (
    <div className="max-w-[680px]">
      <title>My profile | The Grid</title>
      <h1>My profile</h1>

      <div className="mb-8 flex items-center gap-4">
        {/* Google refuses to serve some pictures when it is told which site shows them. */}
        <img
          src={me.profile_picture}
          alt="Your profile"
          referrerPolicy="no-referrer"
          className="size-24 shrink-0 rounded-md border border-line object-cover"
        />
        <div className="min-w-0">
          <p className="mb-1 font-semibold">{me.email}</p>
          {student && <p className="mb-1 text-muted">Student ID {student.student_id}</p>}
          <p className="mb-0 flex flex-wrap gap-2">
            {me.roles.map(({ role }) => <span key={role} className="status">{ROLES[role]}</span>)}
            {me.is_banned && <span className="status">Banned</span>}
          </p>
        </div>
      </div>

      <form className="grid gap-4" onSubmit={handleSubmit} onChange={() => setSaved(false)}>
        <div>
          <label htmlFor="name">Name</label>
          <input id="name" name="name" defaultValue={me.name} autoComplete="name" maxLength={100} required />
        </div>
        <div>
          <label htmlFor="gender">Gender</label>
          <select id="gender" name="gender" defaultValue={me.gender}>
            <option value="FEMALE">Female</option>
            <option value="MALE">Male</option>
          </select>
        </div>
        {optionalFields.map(({ name, label, value, max, type = 'text' }) => (
          <div key={name}>
            <label htmlFor={name}>{label} (optional)</label>
            <input id={name} name={name} type={type} defaultValue={value ?? ''} maxLength={max} />
          </div>
        ))}
        <div>
          <label htmlFor="picture">New picture (optional)</label>
          <input id="picture" name="picture" type="file" accept="image/jpeg,image/png,image/gif,image/webp" />
        </div>

        {error && <p className="error mb-0" role="alert">{error}</p>}
        <div className="flex items-center gap-4">
          <button className="primary" disabled={saving}>{saving ? 'Saving...' : 'Save changes'}</button>
          <span role="status">{saved && 'Saved.'}</span>
        </div>
      </form>
    </div>
  )
}
