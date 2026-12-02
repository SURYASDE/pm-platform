import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { api } from '../api';
import { ErrorBox, Field, PRIORITY_LABELS, Spinner, STATUS_LABELS } from '../components/ui.jsx';

export default function TaskDetails() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [task, setTask] = useState(null);
  const [members, setMembers] = useState([]);
  const [form, setForm] = useState(null);
  const [error, setError] = useState('');
  const [actionError, setActionError] = useState('');
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);

  const toForm = (t) => ({
    title: t.title,
    description: t.description,
    status: t.status,
    priority: t.priority,
    assignee_id: t.assignee ? String(t.assignee.id) : '',
    due_date: t.due_date || '',
  });

  const load = useCallback(() => {
    setError('');
    api
      .getTask(id)
      .then(async (res) => {
        setTask(res.data);
        setForm(toForm(res.data));
        const project = await api.getProject(res.data.project_id);
        setMembers(project.data.members);
      })
      .catch((e) => setError(e.message));
  }, [id]);

  useEffect(load, [load]);

  if (error) return <ErrorBox message={error} onRetry={load} />;
  if (!task || !form) return <Spinner label="Loading task..." />;

  const set = (key) => (e) => {
    setForm({ ...form, [key]: e.target.value });
    setSaved(false);
  };

  const onSave = async (ev) => {
    ev.preventDefault();
    if (!form.title.trim()) return setActionError('The task needs a title');
    setBusy(true);
    setActionError('');
    try {
      const res = await api.updateTask(task.id, {
        title: form.title,
        description: form.description,
        status: form.status,
        priority: form.priority,
        assignee_id: form.assignee_id ? Number(form.assignee_id) : null,
        due_date: form.due_date || null,
      });
      setTask(res.data);
      setForm(toForm(res.data));
      setSaved(true);
    } catch (e) {
      setActionError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const onDelete = async () => {
    if (!window.confirm('Delete this task?')) return;
    setActionError('');
    try {
      await api.deleteTask(task.id);
      navigate(`/projects/${task.project_id}`);
    } catch (e) {
      setActionError(e.message);
    }
  };

  return (
    <>
      <p>
        <Link to={`/projects/${task.project_id}`}>← Back to project</Link>
      </p>
      <h1>Task #{task.id}</h1>
      <p className="muted">
        Created {new Date(task.created_at).toLocaleString()} · Updated {new Date(task.updated_at).toLocaleString()}
      </p>

      <form className="card" onSubmit={onSave} noValidate>
        <ErrorBox message={actionError} />
        {saved && <div className="success">Task saved.</div>}
        <Field label="Title">
          <input value={form.title} onChange={set('title')} />
        </Field>
        <Field label="Description">
          <textarea rows="3" value={form.description} onChange={set('description')} />
        </Field>
        <div className="grid3">
          <Field label="Status">
            <select value={form.status} onChange={set('status')}>
              {Object.entries(STATUS_LABELS).map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Priority">
            <select value={form.priority} onChange={set('priority')}>
              {Object.entries(PRIORITY_LABELS).map(([v, l]) => (
                <option key={v} value={v}>
                  {l}
                </option>
              ))}
            </select>
          </Field>
          <Field label="Assignee">
            <select value={form.assignee_id} onChange={set('assignee_id')}>
              <option value="">Unassigned</option>
              {members.map((m) => (
                <option key={m.user_id} value={m.user_id}>
                  {m.full_name}
                </option>
              ))}
            </select>
          </Field>
        </div>
        <Field label="Due date">
          <input type="date" value={form.due_date} onChange={set('due_date')} />
        </Field>
        <div className="row">
          <button className="primary" disabled={busy}>
            {busy ? 'Saving...' : 'Save changes'}
          </button>
          <button type="button" className="danger" onClick={onDelete}>
            Delete task
          </button>
        </div>
      </form>
    </>
  );
}
