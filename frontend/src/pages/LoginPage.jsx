import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  BarChart3,
  Eye,
  EyeOff,
  Lock,
  LogIn,
  Mail,
  Moon,
  PiggyBank,
  Sparkles,
  Sun,
  Wallet,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

export default function LoginPage() {
  const { login } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');
    setSubmitting(true);

    try {
      await login(email.trim(), password);
      navigate('/transactions', { replace: true });
    } catch (err) {
      setError(err.message || 'Giriş yapılamadı.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-split-shell">
      <section className="auth-showcase" aria-label="Uygulama Tanıtımı">
        <div className="auth-showcase-brand">
          <span className="brand-logo" aria-hidden="true">
            <Wallet size={21} />
          </span>
          <div className="brand-text">
            <span className="brand-title">Bütçe Takip</span>
            <span className="brand-subtitle">Yapay Zekâ Destekli Finans Paneli</span>
          </div>
        </div>

        <div className="auth-showcase-body">
          <span className="auth-badge">
            <Sparkles size={14} />
            Akıllı Kişisel Bütçe Yönetimi
          </span>
          <h1 className="auth-showcase-title">
            Gelir ve giderlerinizi tek panelden güvenle yönetin.
          </h1>
          <p className="auth-showcase-desc">
            Doğal dille hızlı işlem ekleyin, aylık kategori limitlerinizi takip
            edin ve harcama eğilimlerinizi gerçek zamanlı analizlerle görün.
          </p>

          <div className="auth-feature-list">
            <div className="auth-feature-item">
              <span className="auth-feature-icon feat-ai" aria-hidden="true">
                <Sparkles size={18} />
              </span>
              <div>
                <h3>Doğal Dille Harcama Girişi</h3>
                <p>
                  Tek cümleyle harcamalarınızı ayrıştırın, önizleyip onaylayarak
                  anında kaydedin.
                </p>
              </div>
            </div>

            <div className="auth-feature-item">
              <span className="auth-feature-icon feat-income" aria-hidden="true">
                <PiggyBank size={18} />
              </span>
              <div>
                <h3>Aylık Bütçe Limitleri ve Uyarılar</h3>
                <p>
                  Kategori bazlı limitler belirleyin, aşım ve eşik durumlarında
                  anında bildirim alın.
                </p>
              </div>
            </div>

            <div className="auth-feature-item">
              <span className="auth-feature-icon feat-blue" aria-hidden="true">
                <BarChart3 size={18} />
              </span>
              <div>
                <h3>Raporlar, Tahmin ve Anomali Tespiti</h3>
                <p>
                  Kategori dağılımı, gelecek ay harcama tahmini ve olağandışı
                  gider analizlerini inceleyin.
                </p>
              </div>
            </div>
          </div>
        </div>

        <div className="auth-showcase-footer">
          Kişisel Bütçe ve Harcama Takip Sistemi
        </div>
      </section>

      <section className="auth-form-pane">
        <div className="auth-theme-corner">
          <button
            type="button"
            className="icon-btn"
            onClick={toggleTheme}
            aria-label={isDark ? 'Açık temaya geç' : 'Koyu temaya geç'}
            title={isDark ? 'Açık temaya geç' : 'Koyu temaya geç'}
          >
            {isDark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
        </div>

        <div className="auth-card">
          <h2 className="auth-title">Giriş Yap</h2>
          <p className="muted-text">
            Kişisel bütçe ve harcama takip hesabınıza girin.
          </p>

          {error && (
            <div className="alert alert-error" style={{ marginTop: '1rem' }}>
              <AlertCircle size={18} style={{ flexShrink: 0 }} />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="auth-form">
            <div className="form-field">
              <label htmlFor="login-email">E-posta</label>
              <div className="input-with-icon">
                <Mail size={17} className="input-lead-icon" aria-hidden="true" />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="ornek@eposta.com"
                  required
                />
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="login-password">Parola</label>
              <div className="input-with-icon has-trailing">
                <Lock size={17} className="input-lead-icon" aria-hidden="true" />
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Parolanızı girin"
                  required
                />
                <button
                  type="button"
                  className="input-trail-btn"
                  onClick={() => setShowPassword((prev) => !prev)}
                  aria-label={showPassword ? 'Parolayı gizle' : 'Parolayı göster'}
                >
                  {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                </button>
              </div>
            </div>

            <button
              type="submit"
              className="btn btn-primary btn-full"
              disabled={submitting}
            >
              <LogIn size={18} />
              <span>{submitting ? 'Giriş yapılıyor...' : 'Giriş Yap'}</span>
            </button>
          </form>

          <p className="auth-footer">
            Hesabınız yok mu? <Link to="/register">Kayıt Ol</Link>
          </p>
        </div>
      </section>
    </div>
  );
}
