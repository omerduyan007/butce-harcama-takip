import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  BarChart3,
  Eye,
  EyeOff,
  Lock,
  Mail,
  Moon,
  PiggyBank,
  Sparkles,
  Sun,
  User,
  UserPlus,
  Wallet,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

export default function RegisterPage() {
  const { register } = useAuth();
  const { isDark, toggleTheme } = useTheme();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');

    if (password.length < 8) {
      setError('Parola en az 8 karakter olmalıdır.');
      return;
    }

    setSubmitting(true);
    try {
      await register(email.trim(), password, fullName.trim());
      navigate('/transactions', { replace: true });
    } catch (err) {
      setError(err.message || 'Kayıt işlemi tamamlanamadı.');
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
            Yeni Hesap Oluşturun
          </span>
          <h1 className="auth-showcase-title">
            Finansal kontrolü dakikalar içinde elinize alın.
          </h1>
          <p className="auth-showcase-desc">
            Ücretsiz hesabınızı oluşturun; kendi kategorilerinizi tanımlayın,
            bütçe hedeflerinizi belirleyin ve yapay zekâ destekli analizlerden
            yararlanın.
          </p>

          <div className="auth-feature-list">
            <div className="auth-feature-item">
              <span className="auth-feature-icon feat-ai" aria-hidden="true">
                <Sparkles size={18} />
              </span>
              <div>
                <h3>Akıllı Doğal Dil Ayrıştırma</h3>
                <p>
                  Harcama cümleleriniz otomatik olarak tutar, tarih ve kategoriye
                  ayrılır.
                </p>
              </div>
            </div>

            <div className="auth-feature-item">
              <span className="auth-feature-icon feat-income" aria-hidden="true">
                <PiggyBank size={18} />
              </span>
              <div>
                <h3>Esnek Kategori ve Bütçe Yönetimi</h3>
                <p>
                  Sistem kategorilerine ek olarak kendi özel gelir ve gider
                  kategorilerinizi ekleyin.
                </p>
              </div>
            </div>

            <div className="auth-feature-item">
              <span className="auth-feature-icon feat-blue" aria-hidden="true">
                <BarChart3 size={18} />
              </span>
              <div>
                <h3>Görsel Aylık Raporlar</h3>
                <p>
                  Gelir, gider, net bakiye ve gelecek ay harcama tahminlerini
                  detaylı takip edin.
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
          <h2 className="auth-title">Kayıt Ol</h2>
          <p className="muted-text">Yeni bir bütçe takip hesabı oluşturun.</p>

          {error && (
            <div className="alert alert-error" style={{ marginTop: '1rem' }}>
              <AlertCircle size={18} style={{ flexShrink: 0 }} />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="auth-form">
            <div className="form-field">
              <label htmlFor="register-name">Ad Soyad</label>
              <div className="input-with-icon">
                <User size={17} className="input-lead-icon" aria-hidden="true" />
                <input
                  id="register-name"
                  type="text"
                  autoComplete="name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Adınız Soyadınız"
                  required
                />
              </div>
            </div>

            <div className="form-field">
              <label htmlFor="register-email">E-posta</label>
              <div className="input-with-icon">
                <Mail size={17} className="input-lead-icon" aria-hidden="true" />
                <input
                  id="register-email"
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
              <label htmlFor="register-password">Parola</label>
              <div className="input-with-icon has-trailing">
                <Lock size={17} className="input-lead-icon" aria-hidden="true" />
                <input
                  id="register-password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="En az 8 karakter"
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
              <UserPlus size={18} />
              <span>
                {submitting ? 'Hesap oluşturuluyor...' : 'Kayıt Ol'}
              </span>
            </button>
          </form>

          <p className="auth-footer">
            Zaten hesabınız var mı? <Link to="/login">Giriş Yap</Link>
          </p>
        </div>
      </section>
    </div>
  );
}
