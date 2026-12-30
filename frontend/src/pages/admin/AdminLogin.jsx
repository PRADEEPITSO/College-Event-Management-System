import { useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { LockKeyhole, Mail, Eye, EyeOff, ShieldCheck, LogIn } from 'lucide-react';
import { toast } from 'react-toastify';
import { useAuth } from '../../context/AuthContext';
import { authService } from '../../services/authService';
import { apiError } from '../../utils/errors';

export default function AdminLogin() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState({ email: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({});

  if (user?.role === 'admin') return <Navigate to="/admin/dashboard" replace />;

  const validate = () => {
    const next = {};
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) next.email = 'Enter a valid email address';
    if (!form.password) next.password = 'Password is required';
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      const data = await authService.adminLogin(form.email.trim(), form.password);
      login(data.user, data.token);
      toast.success('Welcome back, Administrator!');
      navigate('/admin/dashboard', { replace: true });
    } catch (err) {
      toast.error(apiError(err, 'Admin login failed'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="container">
        <div className="auth-card">
          <div className="text-center mb-4">
            <div className="rounded-3 mx-auto mb-3 d-flex align-items-center justify-content-center" style={{ width: 56, height: 56, background: 'var(--navy)', color: '#7ab8ff' }}>
              <ShieldCheck size={28} />
            </div>
            <h2>Admin Login</h2>
            <p className="auth-sub mb-0">Sign in to manage events, students and reports.</p>
          </div>

          <form onSubmit={handleSubmit} noValidate>
            <div className="mb-3">
              <label className="form-label" htmlFor="admin-email">Email address</label>
              <div className="input-group">
                <span className="input-group-text bg-white"><Mail size={17} className="text-muted" /></span>
                <input id="admin-email" type="email" className={`form-control ${errors.email ? 'is-invalid' : ''}`}
                  placeholder="admin@college.edu" value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })} autoComplete="username" />
                {errors.email && <div className="invalid-feedback">{errors.email}</div>}
              </div>
            </div>

            <div className="mb-4">
              <label className="form-label" htmlFor="admin-password">Password</label>
              <div className="input-group">
                <span className="input-group-text bg-white"><LockKeyhole size={17} className="text-muted" /></span>
                <input id="admin-password" type={showPassword ? 'text' : 'password'} className={`form-control ${errors.password ? 'is-invalid' : ''}`}
                  placeholder="Enter your password" value={form.password}
                  onChange={(e) => setForm({ ...form, password: e.target.value })} autoComplete="current-password" />
                <button type="button" className="btn btn-outline-secondary" onClick={() => setShowPassword(!showPassword)} aria-label="Toggle password">
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
                {errors.password && <div className="invalid-feedback">{errors.password}</div>}
              </div>
            </div>

            <button type="submit" disabled={submitting} className="btn-primary-brand w-100 justify-content-center py-2">
              <LogIn size={17} /> {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="text-center mt-4 small">
            <Link to="/">← Back to website</Link>
            <span className="mx-2 text-muted">·</span>
            <Link to="/student/login">Student Login</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
