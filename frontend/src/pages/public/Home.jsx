import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarDays, MapPin, ArrowRight, Search, Tags, ShieldCheck, Users } from 'lucide-react';
import api from '../../services/api';
import Loading from '../../components/Loading';
import { formatDate, truncate } from '../../utils/format';

export default function Home() {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get('/events?published=true&limit=6')
      .then((res) => setEvents(res.data?.events || []))
      .catch(() => setEvents([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <section className="page-header">
        <div className="container-narrow row align-items-center g-4">
          <div className="col-lg-7">
            <span className="badge mb-3 px-3 py-2" style={{ background: 'rgba(122,184,255,0.18)', color: '#b7dbff', fontWeight: 600 }}>
              College Event Management System
            </span>
            <h1 style={{ fontSize: 'clamp(2rem, 4vw, 3rem)', lineHeight: 1.15 }}>
              Discover events. Register in seconds.
            </h1>
            <p className="mt-3 mb-4" style={{ maxWidth: 560, fontSize: '1.08rem' }}>
              A single place for students to explore technical, cultural and sports events on campus,
              and for administrators to manage every detail with clarity.
            </p>
            <div className="d-flex flex-wrap gap-2">
              <Link to="/events" className="btn btn-light fw-semibold px-4 py-2 rounded-3 d-inline-flex align-items-center gap-2" style={{ color: 'var(--navy)' }}>
                Browse Events <ArrowRight size={17} />
              </Link>
              <Link to="/student/register" className="btn btn-outline-light px-4 py-2 rounded-3 fw-semibold">
                Student Registration
              </Link>
            </div>
          </div>
          <div className="col-lg-5 d-none d-lg-block">
            <div className="p-4 rounded-4" style={{ background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.16)' }}>
              <div className="d-flex align-items-center gap-3 mb-3">
                <div className="rounded-3 d-flex align-items-center justify-content-center" style={{ width: 48, height: 48, background: 'rgba(122,184,255,0.22)', color: '#b7dbff' }}>
                  <CalendarDays size={24} />
                </div>
                <div>
                  <div className="fw-bold">All campus events</div>
                  <div className="small text-white-50">Technical · Cultural · Sports · Workshops</div>
                </div>
              </div>
              <div className="row g-3 mt-1 text-center">
                <div className="col-4"><div className="fw-bold fs-4">100%</div><div className="small text-white-50">Online</div></div>
                <div className="col-4"><div className="fw-bold fs-4">2</div><div className="small text-white-50">User Roles</div></div>
                <div className="col-4"><div className="fw-bold fs-4">24/7</div><div className="small text-white-50">Access</div></div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="container-narrow pb-5">
        <div className="row g-4 mb-5">
          {[
            { icon: Search, title: 'Find Events', text: 'Search by keyword and filter by category to find what interests you.' },
            { icon: Users, title: 'One-Click Registration', text: 'Register directly for published events with instant seat confirmation.' },
            { icon: ShieldCheck, title: 'Managed Smoothly', text: 'Admins handle students, events, registrations, attendance and reports.' },
          ].map(({ icon: Icon, title, text }) => (
            <div className="col-md-4" key={title}>
              <div className="card-surface p-4 h-100">
                <div className="rounded-3 mb-3 d-flex align-items-center justify-content-center" style={{ width: 44, height: 44, background: 'var(--primary-light)', color: 'var(--primary)' }}>
                  <Icon size={21} />
                </div>
                <h5 className="fw-bold mb-2" style={{ color: 'var(--navy)' }}>{title}</h5>
                <p className="text-muted mb-0 small">{text}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="d-flex flex-wrap justify-content-between align-items-end mb-4 gap-2">
          <div>
            <h2 className="section-title mb-1">Upcoming Events</h2>
            <p className="text-muted mb-0">Published events open for student registration.</p>
          </div>
          <Link to="/events" className="btn-outline-brand">View All Events <ArrowRight size={16} /></Link>
        </div>

        {loading ? <Loading text="Loading events..." /> : events.length === 0 ? (
          <div className="card-surface empty-state">
            <CalendarDays size={40} className="text-muted" />
            <h4>No published events yet</h4>
            <p className="mb-0">Check back soon or sign in as admin to publish the first event.</p>
          </div>
        ) : (
          <div className="row g-4">
            {events.map((ev) => (
              <div className="col-md-6 col-lg-4" key={ev.id}>
                <div className="card-surface h-100 d-flex flex-column overflow-hidden">
                  <div className="p-4 flex-grow-1">
                    <div className="d-flex justify-content-between align-items-center mb-3 gap-2">
                      <span className="badge-status badge-upcoming">{ev.category_name || 'Event'}</span>
                      <span className="small text-muted"><CalendarDays size={14} className="me-1" />{formatDate(ev.event_date)}</span>
                    </div>
                    <h5 className="fw-bold mb-2" style={{ color: 'var(--navy)' }}>{ev.title}</h5>
                    <p className="text-muted small mb-3">{truncate(ev.description, 115)}</p>
                    <div className="small text-muted d-flex align-items-center gap-1 mb-2">
                      <MapPin size={14} /> {ev.venue || 'To be announced'}
                    </div>
                    <div className="small text-muted d-flex align-items-center gap-1">
                      <Tags size={14} /> {ev.capacity} seats
                    </div>
                  </div>
                  <div className="px-4 pb-4">
                    <Link to={`/events/${ev.id}`} className="btn-primary-brand w-100 justify-content-center">View Details</Link>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
