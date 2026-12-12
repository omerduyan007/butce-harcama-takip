import { useState } from 'react';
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
      <h2 className="card-title">Yeni Kategori Ekle</h2>

      {error && <div className="alert alert-error">{error}</div>}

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
          {submitting ? 'Ekleniyor...' : 'Kategori Ekle'}
        </button>
      </form>

      <div className="category-chip-list">
        {categories.map((cat) => (
          <div key={cat.id} className="category-chip">
            <span>
              {cat.name} ({cat.type === 'EXPENSE' ? 'Gider' : 'Gelir'})
            </span>
            {cat.is_system ? (
              <span
                className="pill-badge pill-muted"
                title="Sistem kategorileri düzenlenemez ve silinemez"
              >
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
                {deletingId === cat.id ? '...' : 'Sil'}
              </button>
            )}
          </div>
        ))}
      </div>
    </section>
  );
}
