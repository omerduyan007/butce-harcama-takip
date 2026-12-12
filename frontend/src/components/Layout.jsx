import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Layout({ children }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand-group">
            <span className="brand-title">Bütçe Takip</span>
            <nav className="nav-links" aria-label="Ana Menü">
              <Link to="/transactions" className="nav-link active">
                İşlemler
              </Link>
            </nav>
          </div>
          <div className="user-actions">
            {user?.full_name && <span className="user-name">{user.full_name}</span>}
            <button type="button" className="btn btn-secondary" onClick={handleLogout}>
              Çıkış
            </button>
          </div>
        </div>
      </header>
      <main className="main-container">{children}</main>
    </div>
  );
}
