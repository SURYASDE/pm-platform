import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../auth.jsx';
import { Empty, ErrorBox, Field, Spinner } from '../components/ui.jsx';

export default function Projects() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState('');
  const [actionError, setActionError] = useState('');
  const [form, setForm] = useState({ name: '', description: '' });
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setError('');
    api
      .listProjects({ page, page_size: 8 })
      .then(setData)
      .catch((e) => setError(e.message));
  }, [page]);

  useEffect(load, [load]);

  const onCreate = async (ev) => {
    ev.preventDefault();
    if (!form.name.trim()) return setFormError('Give the project a name');
    setFormError('');
    setBusy(true);
    try {
      await api.createProject({ name: form.name, description: form.description });
      setForm({ name: '', description: '' });
      setPage(1);
      load();
    } catch (e) {
      setFormError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const onDelete = async (project) => {
    if (!window.confirm(`Delete "${project.name}" and all its tasks?`)) return;
    setActionError('');
    try {
      await api.deleteProject(project.id);
      load();
    } catch (e) {
      setActionError(e.message);
    }
  };

  return (
    <>
      <h1>Projects</h1>

      <form className="card inline-form" onSubmit={onCreate} noValidate>
        <Field label="New project name" error={formError}>
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
        </Field>
        <Field label="Description">
          <input value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        </Field>
        <button className="primary" disabled={busy}>
          {busy ? 'Creating...' : 'Create project'}
        </button>
      </form>

      <ErrorBox message={actionError} />
      {error && <ErrorBox message={error} onRetry={load} />}
      {!data && !error && <Spinner label="Loading projects..." />}
      {data && data.data.length === 0 && (
        <Empty title="No projects yet" hint="Create one above to get started." />
      )}

      {data && data.data.length > 0 && (
        <>
          <ul className="list">
            {data.data.map((p) => (
              <li key={p.id} className="card row">
                <div>
                  <Link to={`/projects/${p.id}`}>
                    <strong>{p.name}</strong>
                  </Link>
                  <div className="muted">
                    {p.description || 'No description'} · {p.member_count} member{p.member_count === 1 ? '' : 's'} ·{' '}
                    {p.status}
                  </div>
                </div>
                {p.owner_id === user.id && (
                  <button className="danger" onClick={() => onDelete(p)}>
                    Delete
                  </button>
                )}
              </li>
            ))}
          </ul>
          <Pager meta={data.meta} onPage={setPage} />
        </>
      )}
    </>
  );
}

export function Pager({ meta, onPage }) {
  if (meta.pages <= 1) return null;
  return (
    <div className="pager">
      <button disabled={meta.page <= 1} onClick={() => onPage(meta.page - 1)}>
        Previous
      </button>
      <span className="muted">
        Page {meta.page} of {meta.pages} ({meta.total} total)
      </span>
      <button disabled={meta.page >= meta.pages} onClick={() => onPage(meta.page + 1)}>
        Next
      </button>
    </div>
  );
}
