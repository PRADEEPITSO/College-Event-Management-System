import { useEffect, useState } from 'react';
import { UserCircle2, Save } from 'lucide-react';
import { toast } from 'react-toastify';
import { useAuth } from '../../context/AuthContext';
import { publicService, studentService } from '../../services/authService';
import { apiError } from '../../utils/errors';
import { formatDate } from '../../utils/format';
import Loading from '../../components/Loading';

export default function StudentProfile() {
  const { updateUser } = useAuth();
  const [profile, setProfile] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [form, setForm] = useState({});
  const [passwordForm, setPasswordForm] = useState({ current_password: '', new_password: '' });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const load = () => {
    setLoading(true);
    Promise.all([studentService.getProfile(), publicService.getDepartments()])
      .then(([p, d]) => {
        setProfile(p.profile);
        setForm({
          full_name: p.profile.full_name,
          phone: p.profile.phone || '',
          department_id: p.profile.department_id,
          year_of_study: p.profile.year_of_study || '',
        });
        setDepartments(d.departments || []);
      })
      .catch((err) => toast.error(apiError(err, 'Could not load profile')))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const data = await studentService.updateProfile({
        ...form,
        department_id: Number(form.department_id),
        year_of_study: form.year_of_study ? Number(form.year_of_study) : null,
      });
      setProfile(data.profile);
      updateUser({ full_name: data.profile.full_name, name: data.profile.full_name, department_name: data.profile.department_name });
      toast.success('Profile updated successfully');
    } catch (err) {
      toast.error(apiError(err, 'Could not update profile'));
    } finally {
      setSaving(false);
    }
  };

  const handlePassword = async (e) => {
    e.preventDefault();
    if (passwordForm.new_password.length < 8) { toast.error('New password must be at least 8 characters'); return; }
    setSaving(true);
    try {
      await studentService.updateProfile({ new_password: passwordForm.new_password, current_password: passwordForm.current_password });
      setPasswordForm({ current_password: '', new_password: '' });
      toast.success('Password changed successfully');
    } catch (err) {
      toast.error(apiError(err, 'Could not change password'));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <Loading text="Loading profile..." />;

  return (
    <div>
      <div className="page-header"><div className="container-narrow"><h1>My Profile</h1><p>View and update your student details.</p></div></div>
      <div className="container-narrow pb-5">
        <div className="row g-4">
          <div className="col-lg-8">
            <div className="card-surface p-4">
              <h5 className="fw-bold mb-4 d-flex align-items-center gap-2" style={{ color: 'var(--navy)' }}><UserCircle2 size={20} /> Personal Information</h5>
              <form onSubmit={handleSave}>
                <div className="row g-3">
                  <div className="col-md-6"><label className="form-label">Full name</label><input className="form-control" value={form.full_name || ''} onChange={(e) => setForm({ ...form, full_name: e.target.value })} required /></div>
                  <div className="col-md-6"><label className="form-label">Email (read-only)</label><input className="form-control" value={profile.email} disabled /></div>
                  <div className="col-md-6"><label className="form-label">Roll number (read-only)</label><input className="form-control" value={profile.roll_number} disabled /></div>
                  <div className="col-md-6"><label className="form-label">Phone</label><input className="form-control" value={form.phone || ''} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></div>
                  <div className="col-md-6"><label className="form-label">Department</label>
                    <select className="form-select" value={form.department_id || ''} onChange={(e) => setForm({ ...form, department_id: e.target.value })}>
                      {departments.map((d) => <option key={d.department_id} value={d.department_id}>{d.name}</option>)}
                    </select>
                  </div>
                  <div className="col-md-6"><label className="form-label">Year of study</label>
                    <select className="form-select" value={form.year_of_study || ''} onChange={(e) => setForm({ ...form, year_of_study: e.target.value })}>
                      <option value="">Not set</option>{[1, 2, 3, 4, 5].map((y) => <option key={y} value={y}>Year {y}</option>)}
                    </select>
                  </div>
                </div>
                <button type="submit" disabled={saving} className="btn-primary-brand mt-4"><Save size={16} /> {saving ? 'Saving...' : 'Save Changes'}</button>
              </form>
            </div>
          </div>
          <div className="col-lg-4">
            <div className="card-surface p-4 mb-4">
              <h6 className="fw-bold" style={{ color: 'var(--navy)' }}>Account Summary</h6>
              <div className="small text-muted mt-3">Member since <strong>{formatDate(profile.created_at)}</strong></div>
              <div className="small text-muted mt-2">Confirmed registrations: <strong>{profile.registration_count}</strong></div>
              <div className="small text-muted mt-2">Department: <strong>{profile.department_name}</strong></div>
            </div>
            <div className="card-surface p-4">
              <h6 className="fw-bold mb-3" style={{ color: 'var(--navy)' }}>Change Password</h6>
              <form onSubmit={handlePassword} className="d-flex flex-column gap-3">
                <div><label className="form-label">Current password</label><input type="password" className="form-control" value={passwordForm.current_password} onChange={(e) => setPasswordForm({ ...passwordForm, current_password: e.target.value })} required /></div>
                <div><label className="form-label">New password</label><input type="password" className="form-control" value={passwordForm.new_password} onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })} required minLength={8} /></div>
                <button type="submit" disabled={saving} className="btn-outline-brand justify-content-center">Update Password</button>
              </form>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
