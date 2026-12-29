import { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import {
  ArrowLeftRight,
  BarChart3,
  LogOut,
  Menu,
  Moon,
  PiggyBank,
  Sparkles,
  Sun,
  Wallet,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

function getInitials(name, email) {
  const source = (name || email || 'K').trim();
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export default function Layout({ children }) {
  const { user, logout, toggleAiEnabled } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [togglingAi, setTogglingAi] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleLogout = () => {
    setMobileMenuOpen(false);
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

  const closeMobileMenu = () => setMobileMenuOpen(false);

  return (
    <div className="app-shell">
      <div
        className={`sidebar-backdrop ${mobileMenuOpen ? 'open' : ''}`}
        onClick={closeMobileMenu}
        aria-hidden="true"
      />

      <aside className={`sidebar ${mobileMenuOpen ? 'open' : ''}`} aria-label="Yan Menü">
        <div className="sidebar-header">
          <div className="sidebar-brand">
            <span className="brand-logo" aria-hidden="true">
              <Wallet size={20} />
            </span>
            <div className="brand-text">
              <span className="brand-title">Bütçe Takip</span>
              <span className="brand-subtitle">AI Finans Paneli</span>
            </div>
          </div>
          <button
            type="button"
            className="sidebar-close-btn"
            onClick={closeMobileMenu}
            aria-label="Menüyü kapat"
          >
            <X size={20} />
          </button>
        </div>

        <nav className="sidebar-nav" aria-label="Ana Menü">
          <span className="sidebar-section-label">Yönetim</span>
          <NavLink
            to="/transactions"
            onClick={closeMobileMenu}
            className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
          >
            <ArrowLeftRight size={19} />
            <span>İşlemler</span>
          </NavLink>
          <NavLink
            to="/budgets"
            onClick={closeMobileMenu}
            className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
          >
            <PiggyBank size={19} />
            <span>Bütçe</span>
          </NavLink>
          <NavLink
            to="/reports"
            onClick={closeMobileMenu}
            className={({ isActive }) => `sidebar-link ${isActive ? 'active' : ''}`}
          >
            <BarChart3 size={19} />
            <span>Raporlar</span>
          </NavLink>
        </nav>

        <div className="sidebar-footer">
          {user && (
            <label
              className="sidebar-control-row"
              title="Yapay zekâ özelliklerini aç/kapat"
            >
              <span className="sidebar-control-label">
                <Sparkles
                  size={16}
                  className={user.ai_enabled ? 'ai-icon-active' : ''}
                />
                <span>{user.ai_enabled ? 'AI Açık' : 'AI Kapalı'}</span>
              </span>
              <span className="switch">
                <input
                  type="checkbox"
                  checked={Boolean(user.ai_enabled)}
                  onChange={handleAiToggle}
                  disabled={togglingAi}
                />
                <span className="switch-track" />
              </span>
            </label>
          )}

          <button
            type="button"
            className="theme-toggle-btn"
            onClick={toggleTheme}
            aria-label={isDark ? 'Açık temaya geç' : 'Koyu temaya geç'}
          >
            <span className="sidebar-control-label">
              {isDark ? <Sun size={16} /> : <Moon size={16} />}
              <span>Tema</span>
            </span>
            <span className="theme-pill">{isDark ? 'Koyu' : 'Açık'}</span>
          </button>

          <div className="sidebar-user-card">
            <div className="sidebar-user-info">
              <span className="user-avatar" aria-hidden="true">
                {getInitials(user?.full_name, user?.email)}
              </span>
              <div className="user-meta">
                <span className="user-fullname">
                  {user?.full_name || 'Kullanıcı'}
                </span>
                {user?.email && <span className="user-email">{user.email}</span>}
              </div>
            </div>
            <button
              type="button"
              className="sidebar-logout-btn"
              onClick={handleLogout}
              title="Çıkış Yap"
              aria-label="Çıkış Yap"
            >
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </aside>

      <div className="app-content-area">
        <header className="mobile-topbar">
          <div className="mobile-topbar-left">
            <button
              type="button"
              className="icon-btn"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Menüyü aç"
            >
              <Menu size={20} />
            </button>
            <div className="sidebar-brand">
              <span className="brand-logo" style={{ width: 32, height: 32 }}>
                <Wallet size={17} />
              </span>
              <span style={{ fontWeight: 700, fontSize: '0.98rem' }}>
                Bütçe Takip
              </span>
            </div>
          </div>

          <button
            type="button"
            className="icon-btn"
            onClick={toggleTheme}
            aria-label={isDark ? 'Açık temaya geç' : 'Koyu temaya geç'}
            title={isDark ? 'Açık temaya geç' : 'Koyu temaya geç'}
          >
            {isDark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </header>

        <main className="main-container">{children}</main>
      </div>
    </div>
  );
}
