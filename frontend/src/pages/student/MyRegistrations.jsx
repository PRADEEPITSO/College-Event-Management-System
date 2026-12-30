import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ClipboardList, CalendarDays, MapPin, XCircle } from 'lucide-react';
import { toast } from 'react-toastify';
import { studentService } from '../../services/authService';
import { apiError } from '../../utils/errors';
import { formatDateTime } from '../../utils/format';
import Loading from '../../components/Loading';

export default function MyRegistrations() {
  const [items, setItems] = useState([]);
  const [status, setStatus] = useState('');
  const [loading, setLoading] = useState(true);
  const [actingId, setActingId] = useState(null);

  const load = () => {
    setLoading(true);
    studentService.getRegistrations({ status, limit: 100 })
      .then((data) => setItems(data.items || []))
      .catch((err) => toast.error(apiError(err, 'Could not load registrations')))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, [status]);

  const handleCancel = async (reg) => {
    if (!window.confirm(`Cancel your registration for "${reg.event_title}"?`)) return;
    setActingId(reg.registration_id);
    try {
      const data = await studentService.cancel(reg.registration_id);
      toast.success(data.message);
      load();
    } catch (err) {
      toast.error(apiError(err, 'Could not cancel registration'));
    } finally {
      setActingId(null);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div className="container-narrow"><h1>My Registrations</h1><p>Track the events you have registered for.</p></div>
      </div>
      <div className="container-narrow pb-5">
        <div className="d-flex justify-content-end mb-3">
          <select className="form-select" style={{ maxWidth: 200 }} value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All Status</option>
            <option value="confirmed">Confirmed</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </div>

        {loading ? <Loading text="Loading registrations..." /> : items.length === 0 ? (
          <div className="card-surface empty-state">
            <ClipboardList size={42} className="text-muted" />
            <h4>No registrations found</h4>
            <p className="mb-3">Explore published events and register to see them here.</p>
            <Link to="/events" className="btn-primary-brand">Browse Events</Link>
          </div>
        ) : (
          <div className="card-surface overflow-hidden">
            <div className="table-wrap">
              <table className="table align-middle mb-0">
                <thead><tr><th>Event</th><th>Date</th><th>Venue</th><th>Status</th><th>Attendance</th><th>Action</th></tr></thead>
                <tbody>
                  {items.map((r) => (
                    <tr key={r.registration_id}>
                      <td>
                        <Link to={`/events/${r.event_id}`} className="fw-semibold">{r.event_title}</Link>
                        <div className="small text-muted">{r.category_name}</div>
                      </td>
                      <td><CalendarDays size={14} className="me-1 text-muted" />{formatDateTime(r.event_date)}</td>
                      <td><MapPin size={14} className="me-1 text-muted" />{r.venue}</td>
                      <td><span className={`badge-status ${r.status === 'confirmed' ? 'badge-confirmed' : 'badge-cancelled'}`}>{r.status}</span></td>
                      <td><span className={`badge-status ${r.attendance_status === 'present' ? 'badge-present' : r.attendance_status === 'absent' ? 'badge-absent' : 'badge-completed'}`}>{r.attendance_status || 'not marked'}</span></td>
                      <td>
                        {r.status === 'confirmed' ? (
                          <button className="btn btn-sm btn-outline-danger d-inline-flex align-items-center gap-1"
                            disabled={actingId === r.registration_id} onClick={() => handleCancel(r)}>
                            <XCircle size={15} /> {actingId === r.registration_id ? 'Cancelling...' : 'Cancel'}
                          </button>
                        ) : <span className="text-muted small">—</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
