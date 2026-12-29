import { useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  Check,
  Pencil,
  PlusCircle,
  TrendingDown,
  TrendingUp,
  X,
} from 'lucide-react';

function getTodayIso() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  const day = String(now.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

export default function TransactionForm({
  categories,
  editingTransaction,
  submitting,
  onSubmit,
  onCancelEdit,
}) {
  const [type, setType] = useState('EXPENSE');
  const [amount, setAmount] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [transactionDate, setTransactionDate] = useState(getTodayIso());
  const [description, setDescription] = useState('');
  const [formError, setFormError] = useState('');

  useEffect(() => {
    if (editingTransaction) {
      setType(editingTransaction.type);
      setAmount(String(editingTransaction.amount));
      setCategoryId(
        editingTransaction.category_id !== null &&
          editingTransaction.category_id !== undefined
          ? String(editingTransaction.category_id)
          : '',
      );
      setTransactionDate(editingTransaction.transaction_date || getTodayIso());
      setDescription(editingTransaction.description || '');
      setFormError('');
    } else {
      setType('EXPENSE');
      setAmount('');
      setCategoryId('');
      setTransactionDate(getTodayIso());
      setDescription('');
      setFormError('');
    }
  }, [editingTransaction]);

  const filteredCategories = useMemo(
    () => categories.filter((cat) => cat.type === type),
    [categories, type],
  );

  const handleTypeChange = (nextType) => {
    setType(nextType);
    const stillValid = categories.some(
      (cat) => String(cat.id) === categoryId && cat.type === nextType,
    );
    if (!stillValid) {
      setCategoryId('');
    }
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setFormError('');

    const normalizedAmount = amount.trim().replace(',', '.');
    if (!normalizedAmount || !/^\d+(?:\.\d{1,2})?$/.test(normalizedAmount)) {
      setFormError('Lütfen en fazla 2 ondalık basamaklı geçerli bir TL tutarı girin.');
      return;
    }

    const payload = {
      type,
      amount: normalizedAmount,
      category_id: categoryId ? Number(categoryId) : null,
      transaction_date: transactionDate || null,
      description: description.trim(),
    };

    const succeeded = await onSubmit(payload);
    if (succeeded && !editingTransaction) {
      setAmount('');
      setDescription('');
    }
  };

  return (
    <section className="card">
      <div className="card-header">
        <div className="card-title-group">
          <span
            className={`card-title-icon ${
              type === 'INCOME' ? 'icon-income' : 'icon-expense'
            }`}
            aria-hidden="true"
          >
            {editingTransaction ? <Pencil size={18} /> : <PlusCircle size={18} />}
          </span>
          <div>
            <h2 className="card-title">
              {editingTransaction ? 'İşlemi Düzenle' : 'Yeni İşlem Ekle'}
            </h2>
            <span className="card-subtitle">
              {editingTransaction
                ? 'Seçili işlemin bilgilerini güncelleyin.'
                : 'Gelir veya gider işlemini manuel olarak kaydedin.'}
            </span>
          </div>
        </div>
        {editingTransaction && (
          <span className="pill-badge pill-info">Düzenleme Modu</span>
        )}
      </div>

      {formError && (
        <div className="alert alert-error" style={{ marginBottom: '1rem' }}>
          <AlertCircle size={18} style={{ flexShrink: 0 }} />
          <span>{formError}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} className="tx-form">
        <div className="form-grid">
          <div className="form-field">
            <label>Tür</label>
            <div className="segmented-control" role="group" aria-label="İşlem Türü">
              <button
                type="button"
                className={`segmented-btn ${
                  type === 'EXPENSE' ? 'active-expense' : ''
                }`}
                onClick={() => handleTypeChange('EXPENSE')}
              >
                <TrendingDown size={15} />
                <span>Gider</span>
              </button>
              <button
                type="button"
                className={`segmented-btn ${
                  type === 'INCOME' ? 'active-income' : ''
                }`}
                onClick={() => handleTypeChange('INCOME')}
              >
                <TrendingUp size={15} />
                <span>Gelir</span>
              </button>
            </div>
          </div>

          <div className="form-field">
            <label htmlFor="tx-amount">Tutar (TL)</label>
            <input
              id="tx-amount"
              type="text"
              inputMode="decimal"
              placeholder="Örn. 250.50"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              required
            />
          </div>

          <div className="form-field">
            <label htmlFor="tx-category">Kategori</label>
            <select
              id="tx-category"
              value={categoryId}
              onChange={(e) => setCategoryId(e.target.value)}
            >
              <option value="">Diğer / Kategorisiz</option>
              {filteredCategories.map((cat) => (
                <option key={cat.id} value={String(cat.id)}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>

          <div className="form-field">
            <label htmlFor="tx-date">Tarih</label>
            <input
              id="tx-date"
              type="date"
              value={transactionDate}
              onChange={(e) => setTransactionDate(e.target.value)}
            />
          </div>

          <div className="form-field form-field-wide">
            <label htmlFor="tx-description">Açıklama</label>
            <input
              id="tx-description"
              type="text"
              maxLength={500}
              placeholder="Örn. Haftalık market alışverişi"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>
        </div>

        <div className="form-actions">
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {editingTransaction ? <Check size={16} /> : <PlusCircle size={16} />}
            <span>
              {submitting
                ? 'Kaydediliyor...'
                : editingTransaction
                  ? 'Değişiklikleri Kaydet'
                  : 'İşlem Ekle'}
            </span>
          </button>
          {editingTransaction && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={onCancelEdit}
              disabled={submitting}
            >
              <X size={16} />
              <span>İptal</span>
            </button>
          )}
        </div>
      </form>
    </section>
  );
}
