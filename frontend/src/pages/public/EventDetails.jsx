import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft, CalendarDays, Clock, MapPin, Users, Tags, CheckCircle2, LogIn
} from 'lucide-react';
import { toast } from 'react-toastify';
import { useAuth } from '../../context/AuthContext';
import { publicService, studentService } from '../../services/authService';
import { apiError } from '../../utils/errors';
import { formatDateTime } from '../../utils/format';
import Loading from '../../components/Loading';

export default function EventDetails() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user, isStudent } = useAuth();
  const [event, setEvent] = useState(null);
  const [registration, setRegistration] = useState(null);
  const [loading, setLoading] = useState(true);
  const [acting, setActing] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const data = await publicService.getEvent(id);
      setEvent(data.event);
      if (isStudent) {
        const regs = await studentService.getRegistrations({ limit: 100 });
        setRegistration((regs.items || []).find((r) => r.event_id === Number(id) && r.status === 'confirmed') || null);
      }
    } catch (err) {
      toast.error(apiError(err, 'Could not load event'));
      setEvent(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, [id, isStudent]);

  const handleRegister = async () => {
    setActing(true);
    try {
      const data = await studentService.register(event.event_id);
      toast.success(data.message);
      await load();
    } catch (err) {
      toast.error(apiError(err, 'Registration failed'));
    } finally {
      setActing(false);
    }
  };

  const handleCancel = async () => {
    if (!window.confirm('Are you sure you want to cancel your registration for this event?')) return;
    setActing(true);
    try {
      const data = await studentService.cancel(registration.registration_id);
      toast.success(data.message);
      await load();
    } catch (err) {
      toast.error(apiError(err, 'Cancellation failed'));
    } finally {
      setActing(false);
    }
  };

  if (loading) return <Loading text="Loading event details..." />;
  if (!event) return (
    <div className="container-narrow py-5">
      <div className="card-surface empty-state">
        <h4>Event not found</h4>
        <Link to="/events" className="btn-outline-brand mt-3">Back to Events</Link>
      </div>
    </div>
  );

  return (
    <div>
      <div className="page-header">
        <div className="container-narrow">
          <Link to="/events" className="text-white-50 small d-inline-flex align-items-center gap-1 mb-3"><ArrowLeft size={15} /> All Events</Link>
          <div className="d-flex flex-wrap gap-2 mb-2">
            <span className="badge bg-light text-dark">{event.category_name}</span>
            <span className={`badge-status ${event.registration_open ? 'badge-published' : 'badge-completed'}`}>
              {event.registration_open ? 'Registration Open' : event.available_seats === 0 ? 'Capacity Full' : 'Registration Closed'}
            </span>
          </div>
          <h1>{event.title}</h1>
          <p className="mb-0">Organized by {event.created_by_name || 'College Events Team'}</p>
        </div>
      </div>

      <div className="container-narrow pb-5">
        <div className="row g-4">
          <div className="col-lg-8">
            <div className="card-surface p-4 p-md-5 mb-4">
              <h4 className="fw-bold mb-3" style={{ color: 'var(--navy)' }}>About this event</h4>
              <p style={{ whiteSpace: 'pre-line' }} className="mb-0">{event.description}</p>
            </div>
          </div>
          <div className="col-lg-4">
            <div className="card-surface p-4">
              <h5 className="fw-bold mb-3" style={{ color: 'var(--navy)' }}>Event Information</h5>
              <ul className="list-unstyled d-flex flex-column gap-3 mb-4 small">
                <li className="d-flex align-items-center gap-2"><CalendarDays size={17} className="text-primary" /> {formatDateTime(event.event_date)}</li>
                <li className="d-flex align-items-center gap-2"><Clock size={17} className="text-primary" /> Deadline: {formatDateTime(event.registration_deadline)}</li>
                <li className="d-flex align-items-center gap-2"><MapPin size={17} className="text-primary" /> {event.venue}</li>
                <li className="d-flex align-items-center gap-2"><Tags size={17} className="text-primary" /> {event.category_name}</li>
                <li className="d-flex align-items-center gap-2"><Users size={17} className="text-primary" /> {event.registered_count} / {event.capacity} registered ({event.available_seats} left)</li>
              </ul>

              {registration ? (
                <div>
                  <div className="alert alert-success d-flex align-items-center gap-2 small py-2"><CheckCircle2 size={18} /> You are registered for this event.</div>
                  <button onClick={handleCancel} disabled={acting} className="btn btn-outline-danger w-100">
                    {acting ? 'Processing...' : 'Cancel Registration'}
                  </button>
                </div>
              ) : !isStudent ? (
                <button onClick={() => navigate('/student/login', { state: { from: { pathname: `/events/${id}` } } })} className="btn-primary-brand w-100 justify-content-center">
                  <LogIn size={16} /> Student Login to Register
                </button>
              ) : (
                <button onClick={handleRegister} disabled={acting || !event.registration_open} className="btn-primary-brand w-100 justify-content-center">
                  {acting ? 'Registering...' : event.registration_open ? 'Register Now' : 'Registration Unavailable'}
                </button>
              )}
              {user?.role === 'admin' && <Link to="/admin/events" className="btn btn-outline-secondary w-100 mt-2">Manage in Admin Panel</Link>}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
