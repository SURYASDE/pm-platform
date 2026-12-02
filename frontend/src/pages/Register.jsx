import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { api } from '../api';
import { useAuth } from '../auth.jsx';
import { ErrorBox, Field } from '../components/ui.jsx';

export default function Register() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: '', email: '', password: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [apiError, setApiError] = useState('');
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />;

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const validate = () => {
    const e = {};
    if (!form.full_name.trim()) e.full_name = 'Enter your name';
    if (!/^\S+@\S+\.\S+$/.test(form.email)) e.email = 'Enter a valid email address';
    if (form.password.length < 8) e.password = 'Use at least 8 characters';
    if (form.confirm !== form.password) e.confirm = 'Passwords do not match';
    return e;
  };

  const onSubmit = async (ev) => {
    ev.preventDefault();
    const e = validate();
    setErrors(e);
    if (Object.keys(e).length) return;
    setBusy(true);
    setApiError('');
    try {
      await api.register({ full_name: form.full_name, email: form.email, password: form.password });
      await login(form.email, form.password); // sign in straight after registering
      navigate('/');
    } catch (err) {
      setApiError(err.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <form className="center-card" onSubmit={onSubmit} noValidate>
      <h1>Create account</h1>
      <ErrorBox message={apiError} />
      <Field label="Full name" error={errors.full_name}>
        <input value={form.full_name} onChange={set('full_name')} />
      </Field>
      <Field label="Email" error={errors.email}>
        <input type="email" value={form.email} onChange={set('email')} />
      </Field>
      <Field label="Password" error={errors.password}>
        <input type="password" value={form.password} onChange={set('password')} />
      </Field>
      <Field label="Confirm password" error={errors.confirm}>
        <input type="password" value={form.confirm} onChange={set('confirm')} />
      </Field>
      <button className="primary" disabled={busy}>
        {busy ? 'Creating account...' : 'Register'}
      </button>
      <p className="muted">
        Already registered? <Link to="/login">Log in</Link>
      </p>
    </form>
  );
}
