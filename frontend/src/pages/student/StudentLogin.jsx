import { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { LockKeyhole, Mail, Eye, EyeOff, GraduationCap, LogIn } from 'lucide-react';
import { toast } from 'react-toastify';
import { useAuth } from '../../context/AuthContext';
import { authService } from '../../services/authService';
import { apiError } from '../../utils/errors';

export default function StudentLogin() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({});

  if (user?.role === 'student') return <Navigate to="/events" replace />;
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
      const data = await authService.studentLogin(form.email.trim(), form.password);
      login(data.user, data.token);
      toast.success(`Welcome, ${data.user.full_name.split(' ')[0]}!`);
      const from = location.state?.from?.pathname;
      navigate(from && from.startsWith('/student') ? from : '/events', { replace: true });
    } catch (err) {
      toast.error(apiError(err, 'Student login failed'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="container">
        <div className="auth-card">
          <div className="text-center mb-4">
            <div className="rounded-3 mx-auto mb-3 d-flex align-items-center justify-content-center" style={{ width: 56, height: 56, background: 'var(--primary-light)', color: 'var(--primary)' }}>
              <GraduationCap size={28} />
            </div>
            <h2>Student Login</h2>
            <p className="auth-sub mb-0">Sign in to browse and register for campus events.</p>
          </div>

          <form onSubmit={handleSubmit} noValidate>
            <div className="mb-3">
              <label className="form-label" htmlFor="student-email">Email address</label>
              <div className="input-group">
                <span className="input-group-text bg-white"><Mail size={17} className="text-muted" /></span>
                <input id="student-email" type="email" className={`form-control ${errors.email ? 'is-invalid' : ''}`}
                  placeholder="you@college.edu" value={form.email}
                  onChange={(e) => setForm({ ...form, email: e.target.value })} autoComplete="username" />
                {errors.email && <div className="invalid-feedback">{errors.email}</div>}
              </div>
            </div>

            <div className="mb-4">
              <label className="form-label" htmlFor="student-password">Password</label>
              <div className="input-group">
                <span className="input-group-text bg-white"><LockKeyhole size={17} className="text-muted" /></span>
                <input id="student-password" type={showPassword ? 'text' : 'password'} className={`form-control ${errors.password ? 'is-invalid' : ''}`}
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
            New student? <Link to="/student/register" className="fw-semibold">Create an account</Link>
            <span className="mx-2 text-muted">·</span>
            <Link to="/admin/login">Admin Login</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
