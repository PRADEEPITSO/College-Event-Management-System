import { useEffect, useState } from 'react';
import { Link, Navigate, useNavigate } from 'react-router-dom';
import { UserPlus, Eye, EyeOff } from 'lucide-react';
import { toast } from 'react-toastify';
import { useAuth } from '../../context/AuthContext';
import { authService, publicService } from '../../services/authService';
import { apiError } from '../../utils/errors';

const INITIAL = {
  full_name: '', email: '', roll_number: '', phone: '',
  department_id: '', year_of_study: '', password: '', confirm_password: '',
};

export default function StudentRegister() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState(INITIAL);
  const [departments, setDepartments] = useState([]);
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [errors, setErrors] = useState({});

  useEffect(() => {
    publicService.getDepartments()
      .then((d) => setDepartments(d.departments || []))
      .catch((err) => toast.error(apiError(err, 'Could not load departments')));
  }, []);

  if (user) return <Navigate to={user.role === 'admin' ? '/admin/dashboard' : '/events'} replace />;

  const setField = (key, value) => setForm((prev) => ({ ...prev, [key]: value }));

  const validate = () => {
    const next = {};
    if (form.full_name.trim().length < 2) next.full_name = 'Enter your full name (min 2 characters)';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) next.email = 'Enter a valid email address';
    if (!/^[A-Za-z0-9\-_/]{2,30}$/.test(form.roll_number.trim())) next.roll_number = 'Enter a valid roll number';
    if (!form.department_id) next.department_id = 'Select your department';
    if (form.phone.trim() && !/^[0-9+\-\s()]{7,20}$/.test(form.phone.trim())) next.phone = 'Enter a valid phone number';
    if (form.password.length < 8) next.password = 'Password must be at least 8 characters';
    if (form.password !== form.confirm_password) next.confirm_password = 'Passwords do not match';
    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate()) return;
    setSubmitting(true);
    try {
      const payload = {
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        roll_number: form.roll_number.trim().toUpperCase(),
        phone: form.phone.trim() || null,
        department_id: Number(form.department_id),
        year_of_study: form.year_of_study ? Number(form.year_of_study) : null,
        password: form.password,
      };
      const data = await authService.studentRegister(payload);
      login(data.user, data.token);
      toast.success('Registration successful! Welcome to CampusEvents.');
      navigate('/events', { replace: true });
    } catch (err) {
      toast.error(apiError(err, 'Registration failed'));
    } finally {
      setSubmitting(false);
    }
  };

  const inputClass = (key) => `form-control ${errors[key] ? 'is-invalid' : ''}`;

  return (
    <div className="auth-page">
      <div className="container">
        <div className="auth-card wide">
          <div className="text-center mb-4">
            <div className="rounded-3 mx-auto mb-3 d-flex align-items-center justify-content-center" style={{ width: 56, height: 56, background: 'var(--primary-light)', color: 'var(--primary)' }}>
              <UserPlus size={28} />
            </div>
            <h2>Student Registration</h2>
            <p className="auth-sub mb-0">Create your account instantly — no admin approval required.</p>
          </div>

          <form onSubmit={handleSubmit} noValidate>
            <div className="row g-3">
              <div className="col-md-6">
                <label className="form-label">Full name *</label>
                <input className={inputClass('full_name')} value={form.full_name} onChange={(e) => setField('full_name', e.target.value)} placeholder="e.g. Aarav Sharma" />
                {errors.full_name && <div className="invalid-feedback">{errors.full_name}</div>}
              </div>
              <div className="col-md-6">
                <label className="form-label">Roll number *</label>
                <input className={inputClass('roll_number')} value={form.roll_number} onChange={(e) => setField('roll_number', e.target.value)} placeholder="e.g. 23CSE042" />
                {errors.roll_number && <div className="invalid-feedback">{errors.roll_number}</div>}
              </div>
              <div className="col-md-6">
                <label className="form-label">College email *</label>
                <input type="email" className={inputClass('email')} value={form.email} onChange={(e) => setField('email', e.target.value)} placeholder="you@college.edu" />
                {errors.email && <div className="invalid-feedback">{errors.email}</div>}
              </div>
              <div className="col-md-6">
                <label className="form-label">Phone number</label>
                <input className={inputClass('phone')} value={form.phone} onChange={(e) => setField('phone', e.target.value)} placeholder="Optional" />
                {errors.phone && <div className="invalid-feedback">{errors.phone}</div>}
              </div>
              <div className="col-md-6">
                <label className="form-label">Department *</label>
                <select className={inputClass('department_id')} value={form.department_id} onChange={(e) => setField('department_id', e.target.value)}>
                  <option value="">Select department</option>
                  {departments.map((d) => <option key={d.department_id} value={d.department_id}>{d.name}</option>)}
                </select>
                {errors.department_id && <div className="invalid-feedback">{errors.department_id}</div>}
              </div>
              <div className="col-md-6">
                <label className="form-label">Year of study</label>
                <select className="form-select" value={form.year_of_study} onChange={(e) => setField('year_of_study', e.target.value)}>
                  <option value="">Select year</option>
                  {[1, 2, 3, 4, 5].map((y) => <option key={y} value={y}>Year {y}</option>)}
                </select>
              </div>
              <div className="col-md-6">
                <label className="form-label">Password *</label>
                <div className="input-group">
                  <input type={showPassword ? 'text' : 'password'} className={inputClass('password')} value={form.password} onChange={(e) => setField('password', e.target.value)} placeholder="Min 8 characters" />
                  <button type="button" className="btn btn-outline-secondary" onClick={() => setShowPassword(!showPassword)} aria-label="Toggle password">
                    {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                  </button>
                  {errors.password && <div className="invalid-feedback">{errors.password}</div>}
                </div>
              </div>
              <div className="col-md-6">
                <label className="form-label">Confirm password *</label>
                <input type={showPassword ? 'text' : 'password'} className={inputClass('confirm_password')} value={form.confirm_password} onChange={(e) => setField('confirm_password', e.target.value)} placeholder="Repeat password" />
                {errors.confirm_password && <div className="invalid-feedback">{errors.confirm_password}</div>}
              </div>
            </div>

            <button type="submit" disabled={submitting} className="btn-primary-brand w-100 justify-content-center mt-4 py-2">
              <UserPlus size={17} /> {submitting ? 'Creating account...' : 'Create Student Account'}
            </button>
          </form>

          <div className="text-center mt-4 small">
            Already registered? <Link to="/student/login" className="fw-semibold">Sign in</Link>
            <span className="mx-2 text-muted">·</span>
            <Link to="/">Back to website</Link>
          </div>
        </div>
      </div>
    </div>
  );
}
