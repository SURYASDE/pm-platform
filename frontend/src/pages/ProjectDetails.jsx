import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../auth.jsx';
import MembersPanel from '../components/MembersPanel.jsx';
import TasksPanel from '../components/TasksPanel.jsx';
import { ErrorBox, Spinner } from '../components/ui.jsx';

export default function ProjectDetails() {
  const { id } = useParams();
  const { user } = useAuth();
  const [project, setProject] = useState(null);
  const [error, setError] = useState('');
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({ name: '', description: '', status: 'active' });
  const [saveError, setSaveError] = useState('');

  const load = useCallback(() => {
    setError('');
    api
      .getProject(id)
      .then((res) => setProject(res.data))
      .catch((e) => setError(e.message));
  }, [id]);

  useEffect(load, [load]);

  if (error) return <ErrorBox message={error} onRetry={load} />;
  if (!project) return <Spinner label="Loading project..." />;

  const isOwner = project.owner_id === user.id;

  const startEdit = () => {
    setForm({ name: project.name, description: project.description, status: project.status });
    setSaveError('');
    setEditing(true);
  };

  const save = async (ev) => {
    ev.preventDefault();
    if (!form.name.trim()) return setSaveError('The project needs a name');
    try {
      const res = await api.updateProject(project.id, form);
      setProject(res.data);
      setEditing(false);
    } catch (e) {
      setSaveError(e.message);
    }
  };

  return (
    <>
      <p>
        <Link to="/projects">← All projects</Link>
      </p>

      {editing ? (
        <form className="card inline-form" onSubmit={save} noValidate>
          <ErrorBox message={saveError} />
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            placeholder="Description"
          />
          <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
            <option value="active">Active</option>
            <option value="archived">Archived</option>
          </select>
          <button className="primary">Save</button>
          <button type="button" onClick={() => setEditing(false)}>
            Cancel
          </button>
        </form>
      ) : (
        <div className="row">
          <div>
            <h1>{project.name}</h1>
            <p className="muted">
              {project.description || 'No description'} · {project.status}
            </p>
          </div>
          {isOwner && <button onClick={startEdit}>Edit project</button>}
        </div>
      )}

      <MembersPanel project={project} isOwner={isOwner} onChange={setProject} />
      <TasksPanel project={project} />
    </>
  );
}
