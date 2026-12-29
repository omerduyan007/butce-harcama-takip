import { useState } from 'react';
import { AlertCircle, Plus, Shield, Tag, Trash2 } from 'lucide-react';
import { createCategory, deleteCategory } from '../api/categories';

export default function CategoryManager({ categories, onCategoriesChanged }) {
  const [name, setName] = useState('');
  const [type, setType] = useState('EXPENSE');
  const [submitting, setSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState('');

  const handleSubmit = async (event) => {
    event.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) {
      setError('Kategori adı boş bırakılamaz.');
      return;
    }

    setSubmitting(true);
    setError('');
    try {
      await createCategory({ name: trimmed, type });
      setName('');
      await onCategoriesChanged();
    } catch (err) {
      setError(err.message || 'Kategori eklenemedi.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (categoryId) => {
    setDeletingId(categoryId);
    setError('');
    try {
      await deleteCategory(categoryId);
      await onCategoriesChanged();
    } catch (err) {
      setError(err.message || 'Kategori silinemedi.');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <section className="card">
      <div className="card-header">
        <div className="card-title-group">
          <span className="card-title-icon" aria-hidden="true">
            <Tag size={18} />
          </span>
          <div>
            <h2 className="card-title">Kategori Yönetimi</h2>
            <span className="card-subtitle">
              Gelir ve giderleriniz için özel kategoriler oluşturun ({categories.length}{' '}
              kategori).
            </span>
          </div>
        </div>
      </div>

      {error && (
        <div className="alert alert-error" style={{ marginBottom: '1rem' }}>
          <AlertCircle size={18} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="category-inline-form">
        <div className="form-field">
          <label htmlFor="cat-name">Kategori Adı</label>
          <input
            id="cat-name"
            type="text"
            maxLength={100}
            placeholder="Örn. Kahve"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
        </div>
        <div className="form-field">
          <label htmlFor="cat-type">Tür</label>
          <select
            id="cat-type"
            value={type}
            onChange={(e) => setType(e.target.value)}
          >
            <option value="EXPENSE">Gider</option>
            <option value="INCOME">Gelir</option>
          </select>
        </div>
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          <Plus size={16} />
          <span>{submitting ? 'Ekleniyor...' : 'Kategori Ekle'}</span>
        </button>
      </form>

      <div className="category-chip-list">
        {categories.map((cat) => {
          const isExpense = cat.type === 'EXPENSE';
          return (
            <div key={cat.id} className="category-chip">
              <span
                className={`category-dot ${
                  isExpense ? 'dot-expense' : 'dot-income'
                }`}
                aria-hidden="true"
              />
              <span>{cat.name}</span>
              <span className="muted-text" style={{ fontSize: '0.76rem' }}>
                ({isExpense ? 'Gider' : 'Gelir'})
              </span>
              {cat.is_system ? (
                <span
                  className="pill-badge pill-muted"
                  title="Sistem kategorileri düzenlenemez ve silinemez"
                >
                  <Shield size={11} />
                  Sistem
                </span>
              ) : (
                <button
                  type="button"
                  className="chip-delete-btn"
                  onClick={() => handleDelete(cat.id)}
                  disabled={deletingId === cat.id}
                  title="Özel kategoriyi sil"
                >
                  <Trash2 size={12} style={{ marginRight: 3 }} />
                  {deletingId === cat.id ? '...' : 'Sil'}
                </button>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
