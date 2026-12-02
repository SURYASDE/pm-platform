import { useState } from 'react';
import { api } from '../api';
import { ErrorBox } from './ui.jsx';

export default function MembersPanel({ project, isOwner, onChange }) {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const add = async (ev) => {
    ev.preventDefault();
    if (!/^\S+@\S+\.\S+$/.test(email)) return setError('Enter the member’s email address');
    setBusy(true);
    setError('');
    try {
      const res = await api.addMember(project.id, email);
      onChange(res.data);
      setEmail('');
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const remove = async (member) => {
    setError('');
    try {
      const res = await api.removeMember(project.id, member.user_id);
      onChange(res.data);
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <section className="card">
      <h2>Members ({project.members.length})</h2>
      <ErrorBox message={error} />
      <ul className="list compact">
        {project.members.map((m) => (
          <li key={m.user_id} className="row">
            <span>
              {m.full_name} <span className="muted">{m.email}</span>
              {m.user_id === project.owner_id && <span className="badge">Owner</span>}
            </span>
            {isOwner && m.user_id !== project.owner_id && (
              <button className="danger" onClick={() => remove(m)}>
                Remove
              </button>
            )}
          </li>
        ))}
      </ul>
      {isOwner && (
        <form className="inline-form" onSubmit={add} noValidate>
          <input
            type="email"
            placeholder="Add member by email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
          <button className="primary" disabled={busy}>
            {busy ? 'Adding...' : 'Add member'}
          </button>
        </form>
      )}
    </section>
  );
}
