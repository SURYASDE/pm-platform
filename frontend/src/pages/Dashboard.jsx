import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../api';
import { ErrorBox, Spinner } from '../components/ui.jsx';

const CARDS = [
  ['total_projects', 'Total projects'],
  ['active_projects', 'Active projects'],
  ['total_tasks', 'Total tasks'],
  ['completed_tasks', 'Completed tasks'],
  ['pending_tasks', 'Pending tasks'],
];

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [error, setError] = useState('');

  const load = useCallback(() => {
    setError('');
    api
      .dashboard()
      .then((res) => setStats(res.data))
      .catch((e) => setError(e.message));
  }, []);

  useEffect(load, [load]);

  if (error) return <ErrorBox message={error} onRetry={load} />;
  if (!stats) return <Spinner label="Loading dashboard..." />;

  return (
    <>
      <h1>Dashboard</h1>
      <div className="stats">
        {CARDS.map(([key, label]) => (
          <div className="stat" key={key}>
            <span className="stat-value">{stats[key]}</span>
            <span className="muted">{label}</span>
          </div>
        ))}
      </div>
      {stats.total_projects === 0 && (
        <p className="muted">
          You have no projects yet. <Link to="/projects">Create your first project</Link>.
        </p>
      )}
    </>
  );
}
