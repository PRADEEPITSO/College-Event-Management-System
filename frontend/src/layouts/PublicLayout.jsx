import { Outlet, Link, NavLink, useNavigate } from 'react-router-dom';
import { CalendarDays, LogIn, UserPlus, LayoutDashboard, LogOut, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { toast } from 'react-toastify';

export default function PublicLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    toast.success('Logged out successfully');
    navigate('/');
  };

  return (
    <div className="page-wrapper">
      <nav className="navbar navbar-expand-lg navbar-dark" style={{ background: 'var(--navy)', padding: '12px 0' }}>
        <div className="container-narrow d-flex flex-wrap align-items-center justify-content-between gap-3">
          <Link to="/" className="navbar-brand d-flex align-items-center gap-2 fw-bold mb-0" style={{ fontSize: '1.15rem' }}>
            <CalendarDays size={24} color="#7ab8ff" />
            <span>CampusEvents</span>
          </Link>
          <button className="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#publicNav">
            <span className="navbar-toggler-icon"></span>
          </button>
          <div className="collapse navbar-collapse flex-grow-0" id="publicNav">
            <ul className="navbar-nav align-items-lg-center gap-lg-3 gap-1">
              <li className="nav-item"><NavLink to="/" end className={({ isActive }) => 'nav-link ' + (isActive ? 'active fw-semibold' : '')}>Home</NavLink></li>
              <li className="nav-item"><NavLink to="/events" className={({ isActive }) => 'nav-link ' + (isActive ? 'active fw-semibold' : '')}>Events</NavLink></li>
              <li className="nav-item"><NavLink to="/about" className={({ isActive }) => 'nav-link ' + (isActive ? 'active fw-semibold' : '')}>About</NavLink></li>
              <li className="nav-item"><NavLink to="/contact" className={({ isActive }) => 'nav-link ' + (isActive ? 'active fw-semibold' : '')}>Contact</NavLink></li>
              {user?.role === 'student' && (
                <>
                  <li className="nav-item"><NavLink to="/student/registrations" className={({ isActive }) => 'nav-link ' + (isActive ? 'active fw-semibold' : '')}>My Registrations</NavLink></li>
                  <li className="nav-item"><NavLink to="/student/profile" className={({ isActive }) => 'nav-link ' + (isActive ? 'active fw-semibold' : '')}><User size={16} className="me-1" />Profile</NavLink></li>
                  <li className="nav-item"><button onClick={handleLogout} className="btn btn-sm btn-outline-light ms-lg-2"><LogOut size={15} className="me-1" />Logout</button></li>
                </>
              )}
              {user?.role === 'admin' && (
                <li className="nav-item"><Link to="/admin/dashboard" className="btn btn-sm btn-light fw-semibold ms-lg-2"><LayoutDashboard size={15} className="me-1" />Admin Panel</Link></li>
              )}
              {!user && (
                <>
                  <li className="nav-item"><Link to="/student/login" className="btn btn-sm btn-outline-light"><LogIn size={15} className="me-1" />Student Login</Link></li>
                  <li className="nav-item"><Link to="/student/register" className="btn btn-sm btn-light fw-semibold"><UserPlus size={15} className="me-1" />Register</Link></li>
                  <li className="nav-item"><Link to="/admin/login" className="nav-link small text-white-50">Admin</Link></li>
                </>
              )}
            </ul>
          </div>
        </div>
      </nav>
      <main className="main-content"><Outlet /></main>
      <footer className="py-4 text-white" style={{ background: 'var(--navy)' }}>
        <div className="container-narrow d-flex flex-wrap justify-content-between align-items-center gap-2 small">
          <span>© {new Date().getFullYear()} College Event Management System · B.Sc. Computer Science Project</span>
          <span className="text-white-50">Built with React, Flask &amp; MySQL</span>
        </div>
      </footer>
    </div>
  );
}
