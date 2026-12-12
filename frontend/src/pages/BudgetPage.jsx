import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  deleteBudget,
  getBudgetStatus,
  listBudgets,
  updateBudget,
  upsertBudget,
} from '../api/budgets';
import { listCategories } from '../api/categories';
import Layout from '../components/Layout';

function getCurrentMonth() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  return `${year}-${month}`;
}

function getProgressBarClass(percentage) {
  const num = Number(percentage);
  if (num >= 100) return 'progress-fill progress-exceeded';
  if (num >= 80) return 'progress-fill progress-warning';
  return 'progress-fill progress-ok';
}

export default function BudgetPage() {
  const [selectedMonth, setSelectedMonth] = useState(getCurrentMonth);
  const [categories, setCategories] = useState([]);
  const [budgets, setBudgets] = useState([]);
  const [statusItems, setStatusItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [editingBudget, setEditingBudget] = useState(null);
  const [categoryId, setCategoryId] = useState('');
  const [limit, setLimit] = useState('');
  const [error, setError] = useState('');

  const expenseCategories = useMemo(
    () => categories.filter((cat) => cat.type === 'EXPENSE'),
    [categories],
  );

  const loadData = useCallback(async (monthValue) => {
    setLoading(true);
    setError('');
    try {
      const [catData, budgetData, statusData] = await Promise.all([
        listCategories(),
        listBudgets(monthValue),
        getBudgetStatus(monthValue),
      ]);
      setCategories(catData);
      setBudgets(budgetData);
      setStatusItems(statusData);
    } catch (err) {
      setError(err.message || 'Bütçe bilgileri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData(selectedMonth);
  }, [selectedMonth, loadData]);

  const handleStartEdit = (budget) => {
    setEditingBudget(budget);
    setCategoryId(
      budget.category_id !== null && budget.category_id !== undefined
        ? String(budget.category_id)
        : '',
    );
    setLimit(String(budget.limit));
    setError('');
  };

  const handleCancelEdit = () => {
    setEditingBudget(null);
    setCategoryId('');
    setLimit('');
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError('');

    const normalizedLimit = limit.trim().replace(',', '.');
    if (!normalizedLimit || !/^\d+(?:\.\d{1,2})?$/.test(normalizedLimit)) {
      setError('Lütfen en fazla 2 ondalık basamaklı geçerli bir TL limiti girin.');
      return;
    }

    setSubmitting(true);
    try {
      if (editingBudget) {
        await updateBudget(editingBudget.id, { limit: normalizedLimit });
        setEditingBudget(null);
      } else {
        await upsertBudget({
          category_id: categoryId ? Number(categoryId) : null,
          month: selectedMonth,
          limit: normalizedLimit,
        });
      }
      setCategoryId('');
      setLimit('');
      await loadData(selectedMonth);
    } catch (err) {
      setError(err.message || 'Bütçe limiti kaydedilemedi.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (budgetId) => {
    setDeletingId(budgetId);
    setError('');
    try {
      await deleteBudget(budgetId);
      if (editingBudget?.id === budgetId) {
        handleCancelEdit();
      }
      await loadData(selectedMonth);
    } catch (err) {
      setError(err.message || 'Bütçe limiti silinemedi.');
    } finally {
      setDeletingId(null);
    }
  };

  const budgetById = useMemo(
    () => new Map(budgets.map((b) => [b.id, b])),
    [budgets],
  );

  return (
    <Layout>
      <div className="page-header">
        <h1>Aylık Bütçe Limitleri</h1>
        <div className="filter-box">
          <label htmlFor="budget-month">Ay Seçimi</label>
          <input
            id="budget-month"
            type="month"
            value={selectedMonth}
            onChange={(e) => {
              if (e.target.value) {
                setSelectedMonth(e.target.value);
              }
            }}
          />
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <section className="card">
        <h2 className="card-title">
          {editingBudget ? 'Bütçe Limitini Düzenle' : 'Bütçe Limiti Tanımla'}
        </h2>
        <form onSubmit={handleSubmit} className="tx-form">
          <div className="form-grid">
            <div className="form-field">
              <label htmlFor="budget-category">Kapsam / Kategori</label>
              <select
                id="budget-category"
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
                disabled={Boolean(editingBudget)}
              >
                <option value="">Genel Aylık Bütçe</option>
                {expenseCategories.map((cat) => (
                  <option key={cat.id} value={String(cat.id)}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="budget-limit">Aylık Limit (TL)</label>
              <input
                id="budget-limit"
                type="text"
                inputMode="decimal"
                placeholder="Örn. 3000.00"
                value={limit}
                onChange={(e) => setLimit(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="form-actions">
            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting
                ? 'Kaydediliyor...'
                : editingBudget
                  ? 'Limiti Güncelle'
                  : 'Limiti Kaydet'}
            </button>
            {editingBudget && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleCancelEdit}
                disabled={submitting}
              >
                İptal
              </button>
            )}
          </div>
        </form>
      </section>

      <section className="card">
        <h2 className="card-title">Bütçe Gerçekleşme Durumu ({selectedMonth})</h2>
        {loading ? (
          <p className="muted-text">Bütçe durumu yükleniyor...</p>
        ) : statusItems.length === 0 ? (
          <p className="muted-text">
            Bu ay için henüz tanımlanmış bir bütçe limiti bulunmuyor.
          </p>
        ) : (
          <div className="budget-list">
            {statusItems.map((item) => {
              const widthPct = Math.min(100, Math.max(0, Number(item.percentage)));
              const budgetRecord = budgetById.get(item.budget_id);

              return (
                <div key={item.budget_id} className="budget-item">
                  <div className="budget-item-top">
                    <div>
                      <strong>{item.category_name}</strong>
                      <span className="budget-numbers">
                        {item.spent} TL / {item.limit} TL (%{item.percentage})
                      </span>
                    </div>
                    <div className="row-actions">
                      {budgetRecord && (
                        <button
                          type="button"
                          className="btn btn-small btn-secondary"
                          onClick={() => handleStartEdit(budgetRecord)}
                        >
                          Düzenle
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-small btn-danger"
                        onClick={() => handleDelete(item.budget_id)}
                        disabled={deletingId === item.budget_id}
                      >
                        {deletingId === item.budget_id ? 'Siliniyor...' : 'Sil'}
                      </button>
                    </div>
                  </div>
                  <div className="progress-track">
                    <div
                      className={getProgressBarClass(item.percentage)}
                      style={{ width: `${widthPct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>
    </Layout>
  );
}
