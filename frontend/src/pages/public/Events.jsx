import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { CalendarDays, MapPin, Search, Users, Tags, ArrowRight } from 'lucide-react';
import { toast } from 'react-toastify';
import { publicService } from '../../services/authService';
import { apiError } from '../../utils/errors';
import { formatDate, truncate } from '../../utils/format';
import Loading from '../../components/Loading';

export default function Events() {
  const [events, setEvents] = useState([]);
  const [categories, setCategories] = useState([]);
  const [search, setSearch] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    publicService.getCategories()
      .then((d) => setCategories(d.categories || []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    publicService.getEvents({ search, category_id: categoryId, page, limit: 9 })
      .then((data) => {
        if (!active) return;
        setEvents(data.events || []);
        setTotalPages(data.total_pages || 1);
        setTotal(data.total || 0);
      })
      .catch((err) => { if (active) toast.error(apiError(err, 'Could not load events')); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [search, categoryId, page]);

  return (
    <div>
      <div className="page-header">
        <div className="container-narrow">
          <h1>Explore Events</h1>
          <p>Find published campus events and register in a few clicks.</p>
        </div>
      </div>

      <div className="container-narrow pb-5">
        <div className="card-surface p-3 p-md-4 mb-4">
          <div className="row g-3 align-items-center">
            <div className="col-md-7">
              <div className="input-group">
                <span className="input-group-text bg-white"><Search size={18} className="text-muted" /></span>
                <input className="form-control" placeholder="Search events by title, description, venue or category..."
                  value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} />
              </div>
            </div>
            <div className="col-md-4">
              <select className="form-select" value={categoryId} onChange={(e) => { setCategoryId(e.target.value); setPage(1); }}>
                <option value="">All Categories</option>
                {categories.map((c) => <option key={c.category_id} value={c.category_id}>{c.name}</option>)}
              </select>
            </div>
            <div className="col-md-1 text-md-end text-muted small">{total} found</div>
          </div>
        </div>

        {loading ? <Loading text="Loading events..." /> : events.length === 0 ? (
          <div className="card-surface empty-state">
            <CalendarDays size={42} className="text-muted" />
            <h4>No events found</h4>
            <p className="mb-0">Try a different search term or category.</p>
          </div>
        ) : (
          <>
            <div className="row g-4">
              {events.map((ev) => (
                <div className="col-md-6 col-lg-4" key={ev.event_id}>
                  <div className="card-surface h-100 d-flex flex-column overflow-hidden">
                    <div className="p-4 flex-grow-1">
                      <div className="d-flex justify-content-between align-items-center gap-2 mb-3">
                        <span className="badge-status badge-upcoming">{ev.category_name}</span>
                        <span className={`badge-status ${ev.registration_open ? 'badge-published' : 'badge-completed'}`}>
                          {ev.registration_open ? 'Open' : ev.available_seats === 0 ? 'Full' : 'Closed'}
                        </span>
                      </div>
                      <h5 className="fw-bold mb-2" style={{ color: 'var(--navy)' }}>{ev.title}</h5>
                      <p className="text-muted small mb-3">{truncate(ev.description, 120)}</p>
                      <div className="small text-muted d-flex align-items-center gap-1 mb-2"><CalendarDays size={14} /> {formatDate(ev.event_date)}</div>
                      <div className="small text-muted d-flex align-items-center gap-1 mb-2"><MapPin size={14} /> {ev.venue}</div>
                      <div className="small text-muted d-flex align-items-center gap-1">
                        <Users size={14} /> {ev.available_seats} of {ev.capacity} seats left
                      </div>
                    </div>
                    <div className="px-4 pb-4">
                      <Link to={`/events/${ev.event_id}`} className="btn-primary-brand w-100 justify-content-center">
                        View Details <ArrowRight size={16} />
                      </Link>
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {totalPages > 1 && (
              <div className="d-flex justify-content-center align-items-center gap-2 mt-5">
                <button className="btn btn-outline-secondary btn-sm" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
                <span className="small text-muted mx-2">Page {page} of {totalPages}</span>
                <button className="btn btn-outline-secondary btn-sm" disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next</button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
}
