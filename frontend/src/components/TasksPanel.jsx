import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import { Pager } from '../pages/Projects.jsx';
import { Empty, ErrorBox, Field, PRIORITY_LABELS, Spinner, STATUS_LABELS } from './ui.jsx';

const EMPTY_FORM = { title: '', description: '', assignee_id: '', priority: 'medium', due_date: '' };

export default function TasksPanel({ project }) {
  const [searchInput, setSearchInput] = useState('');
  const [filters, setFilters] = useState({ search: '', status: '', priority: '' });
  const [page, setPage] = useState(1);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionError, setActionError] = useState('');
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState('');
  const [busy, setBusy] = useState(false);

  // Wait 300 ms after typing stops before searching
  useEffect(() => {
    const t = setTimeout(() => {
      setFilters((f) => ({ ...f, search: searchInput }));
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [searchInput]);

  const load = useCallback(() => {
    setLoading(true);
    setError('');
    api
      .listTasks(project.id, { ...filters, page, page_size: 8 })
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [project.id, filters, page]);

  useEffect(load, [load]);

  const setFilter = (key) => (e) => {
    setFilters({ ...filters, [key]: e.target.value });
    setPage(1);
  };

  const onCreate = async (ev) => {
    ev.preventDefault();
    if (!form.title.trim()) return setFormError('Give the task a title');
    setBusy(true);
    setFormError('');
    try {
      await api.createTask(project.id, {
        title: form.title,
        description: form.description,
        priority: form.priority,
        assignee_id: form.assignee_id ? Number(form.assignee_id) : null,
        due_date: form.due_date || null,
      });
      setForm(EMPTY_FORM);
      setShowForm(false);
      setPage(1);
      load();
    } catch (e) {
      setFormError(e.message);
    } finally {
      setBusy(false);
    }
  };

  const changeStatus = async (task, status) => {
    setActionError('');
    try {
      await api.updateTask(task.id, { status });
    } catch (e) {
      setActionError(e.message); // e.g. the completion policy explains what is missing
    }
    load();
  };

  return (
    <section className="card">
      <div className="row">
        <h2>Tasks</h2>
        <button className="primary" onClick={() => setShowForm(!showForm)}>
          {showForm ? 'Close' : 'New task'}
        </button>
      </div>

      {showForm && (
        <form className="subform" onSubmit={onCreate} noValidate>
          <ErrorBox message={formError} />
          <Field label="Title">
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
          </Field>
          <Field label="Description">
            <textarea
              rows="2"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </Field>
          <div className="grid3">
            <Field label="Assignee">
              <select value={form.assignee_id} onChange={(e) => setForm({ ...form, assignee_id: e.target.value })}>
                <option value="">Unassigned</option>
                {project.members.map((m) => (
                  <option key={m.user_id} value={m.user_id}>
                    {m.full_name}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Priority">
              <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })}>
                {Object.entries(PRIORITY_LABELS).map(([v, l]) => (
                  <option key={v} value={v}>
                    {l}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="Due date">
              <input type="date" value={form.due_date} onChange={(e) => setForm({ ...form, due_date: e.target.value })} />
            </Field>
          </div>
          <button className="primary" disabled={busy}>
            {busy ? 'Creating...' : 'Create task'}
          </button>
        </form>
      )}

      <div className="filters">
        <input placeholder="Search tasks" value={searchInput} onChange={(e) => setSearchInput(e.target.value)} />
        <select value={filters.status} onChange={setFilter('status')}>
          <option value="">All statuses</option>
          {Object.entries(STATUS_LABELS).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
        <select value={filters.priority} onChange={setFilter('priority')}>
          <option value="">All priorities</option>
          {Object.entries(PRIORITY_LABELS).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
      </div>

      <ErrorBox message={actionError} />
      {error && <ErrorBox message={error} onRetry={load} />}
      {loading && !data && <Spinner label="Loading tasks..." />}
      {data && data.data.length === 0 && !loading && (
        <Empty
          title="No tasks found"
          hint={filters.search || filters.status || filters.priority ? 'Try clearing the filters.' : 'Create the first task.'}
        />
      )}

      {data && data.data.length > 0 && (
        <>
          <ul className="list compact">
            {data.data.map((t) => (
              <li key={t.id} className="row">
                <div>
                  <Link to={`/tasks/${t.id}`}>
                    <strong>{t.title}</strong>
                  </Link>
                  <div className="muted">
                    {PRIORITY_LABELS[t.priority]} priority · {t.assignee ? t.assignee.full_name : 'Unassigned'}
                    {t.due_date ? ` · due ${t.due_date}` : ''}
                  </div>
                </div>
                <select value={t.status} onChange={(e) => changeStatus(t, e.target.value)} aria-label="Task status">
                  {Object.entries(STATUS_LABELS).map(([v, l]) => (
                    <option key={v} value={v}>
                      {l}
                    </option>
                  ))}
                </select>
              </li>
            ))}
          </ul>
          <Pager meta={data.meta} onPage={setPage} />
        </>
      )}
    </section>
  );
}
