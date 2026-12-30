import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard, Users, CalendarRange, Tags, ClipboardList,
  CheckSquare, BarChart3, UserCog, LogOut, CalendarDays, Home
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { toast } from 'react-toastify';

const links = [
  { to: '/admin/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/admin/students', label: 'Students', icon: Users },
  { to: '/admin/events', label: 'Events', icon: CalendarRange },
  { to: '/admin/categories', label: 'Categories', icon: Tags },
  { to: '/admin/registrations', label: 'Registrations', icon: ClipboardList },
  { to: '/admin/attendance', label: 'Attendance', icon: CheckSquare },
  { to: '/admin/reports', label: 'Reports', icon: BarChart3 },
  { to: '/admin/profile', label: 'Profile', icon: UserCog },
];

export default function AdminLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    toast.success('Logged out successfully');
    navigate('/admin/login');
  };

  return (
    <div className="d-flex" style={{ minHeight: '100vh', background: 'var(--bg)' }}>
      <aside className="flex-shrink-0 d-none d-lg-flex flex-column p-3" style={{ width: 250, background: 'var(--navy)', color: '#fff' }}>
        <div className="d-flex align-items-center gap-2 px-2 py-3 mb-3 border-bottom border-light border-opacity-25">
          <CalendarDays size={24} color="#7ab8ff" />
          <div>
            <div className="fw-bold" style={{ letterSpacing: '0.2px' }}>CampusEvents</div>
            <div className="small text-white-50">Admin Panel</div>
          </div>
        </div>
        <nav className="d-flex flex-column gap-1 flex-grow-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) =>
              'd-flex align-items-center gap-3 px-3 py-2 rounded-3 text-decoration-none ' +
              (isActive ? 'fw-semibold' : 'text-white-50')
            } style={({ isActive }) => isActive ? { background: 'var(--primary)', color: '#fff' } : {}}>
              <Icon size={18} /> {label}
            </NavLink>
          ))}
        </nav>
        <button onClick={handleLogout} className="btn btn-outline-light btn-sm d-flex align-items-center justify-content-center gap-2 mt-3 py-2">
          <LogOut size={16} /> Logout
        </button>
      </aside>

      <div className="flex-grow-1 d-flex flex-column" style={{ minWidth: 0 }}>
        <header className="d-flex align-items-center justify-content-between px-4 py-3 bg-white border-bottom" style={{ borderColor: 'var(--border)' }}>
          <div className="d-flex align-items-center gap-3">
            <button className="btn btn-sm btn-outline-secondary d-lg-none" type="button" data-bs-toggle="offcanvas" data-bs-target="#adminMenu">
              ☰
            </button>
            <span className="fw-bold" style={{ color: 'var(--navy)' }}>Admin Console</span>
          </div>
          <div className="d-flex align-items-center gap-3">
            <Link to="/" className="btn btn-sm btn-outline-secondary d-none d-sm-inline-flex align-items-center gap-1"><Home size={15} /> View Site</Link>
            <div className="small text-end">
              <div className="fw-semibold" style={{ color: 'var(--navy)' }}>{user?.name || 'Administrator'}</div>
              <div className="text-muted" style={{ fontSize: '0.75rem' }}>Admin</div>
            </div>
          </div>
        </header>
        <main className="p-4 flex-grow-1"><Outlet /></main>
      </div>

      <div className="offcanvas offcanvas-start d-lg-none" tabIndex="-1" id="adminMenu" style={{ background: 'var(--navy)', color: '#fff', width: 250 }}>
        <div className="offcanvas-header border-bottom border-light border-opacity-25">
          <h5 className="offcanvas-title d-flex align-items-center gap-2"><CalendarDays size={20} /> Admin Panel</h5>
          <button type="button" className="btn-close btn-close-white" data-bs-dismiss="offcanvas"></button>
        </div>
        <div className="offcanvas-body d-flex flex-column gap-1">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink key={to} to={to} className={({ isActive }) =>
              'd-flex align-items-center gap-3 px-3 py-2 rounded-3 text-decoration-none ' +
              (isActive ? 'fw-semibold' : 'text-white-50')
            } style={({ isActive }) => isActive ? { background: 'var(--primary)', color: '#fff' } : {}} data-bs-dismiss="offcanvas">
              <Icon size={18} /> {label}
            </NavLink>
          ))}
          <button onClick={handleLogout} className="btn btn-outline-light btn-sm mt-3"><LogOut size={15} className="me-1" /> Logout</button>
        </div>
      </div>
    </div>
  );
}
