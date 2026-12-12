import { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Layout({ children }) {
  const { user, logout, toggleAiEnabled } = useAuth();
  const navigate = useNavigate();
  const [togglingAi, setTogglingAi] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  const handleAiToggle = async (event) => {
    setTogglingAi(true);
    try {
      await toggleAiEnabled(event.target.checked);
    } finally {
      setTogglingAi(false);
    }
  };

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand-group">
            <span className="brand-title">Bütçe Takip</span>
            <nav className="nav-links" aria-label="Ana Menü">
              <NavLink
                to="/transactions"
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              >
                İşlemler
              </NavLink>
              <NavLink
                to="/budgets"
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              >
                Bütçe
              </NavLink>
              <NavLink
                to="/reports"
                className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
              >
                Raporlar
              </NavLink>
            </nav>
          </div>
          <div className="user-actions">
            {user && (
              <label className="ai-toggle" title="Yapay zeka özelliklerini aç/kapat">
                <input
                  type="checkbox"
                  checked={Boolean(user.ai_enabled)}
                  onChange={handleAiToggle}
                  disabled={togglingAi}
                />
                <span>{user.ai_enabled ? 'AI Açık' : 'AI Kapalı'}</span>
              </label>
            )}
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
