import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  Calendar,
  Check,
  Pencil,
  PiggyBank,
  PlusCircle,
  ShieldCheck,
  Target,
  Trash2,
  TrendingDown,
  Wallet,
  X,
} from 'lucide-react';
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

function getStatusBadge(percentage) {
  const num = Number(percentage);
  if (num >= 100) {
    return { label: 'Limit Aşıldı', className: 'pill-badge pill-expense' };
  }
  if (num >= 80) {
    return { label: 'Eşik Uyarısı', className: 'pill-badge pill-warning' };
  }
  return { label: 'Normal', className: 'pill-badge pill-income' };
}

function formatTl(value) {
  const num = Number(value) || 0;
  return `${num.toLocaleString('tr-TR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} TL`;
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

  const budgetSummary = useMemo(() => {
    let totalLimit = 0;
    let totalSpent = 0;
    let exceededCount = 0;
    let warningCount = 0;

    for (const item of statusItems) {
      totalLimit += Number(item.limit) || 0;
      totalSpent += Number(item.spent) || 0;
      const pct = Number(item.percentage) || 0;
      if (pct >= 100) {
        exceededCount += 1;
      } else if (pct >= 80) {
        warningCount += 1;
      }
    }

    return {
      totalLimit,
      totalSpent,
      remaining: totalLimit - totalSpent,
      exceededCount,
      warningCount,
      alertTotal: exceededCount + warningCount,
    };
  }, [statusItems]);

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
        <div className="page-header-text">
          <h1>Aylık Bütçe Limitleri</h1>
          <p className="page-subtitle">
            {selectedMonth} dönemi için genel ve kategori bazlı harcama
            limitlerinizi takip edin.
          </p>
        </div>
        <div className="filter-box">
          <label htmlFor="budget-month">Ay Seçimi</label>
          <div className="month-input-wrap">
            <Calendar size={16} className="month-input-icon" aria-hidden="true" />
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
      </div>

      {error && (
        <div className="alert alert-error">
          <AlertCircle size={18} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
      )}

      <section className="kpi-grid" aria-label="Bütçe Özet İstatistikleri">
        <div className="kpi-card kpi-balance">
          <div className="kpi-top">
            <span className="kpi-label">Tanımlı Toplam Limit</span>
            <span className="kpi-icon-badge" aria-hidden="true">
              <Target size={20} />
            </span>
          </div>
          <div className="kpi-value">{formatTl(budgetSummary.totalLimit)}</div>
          <span className="kpi-meta">{statusItems.length} bütçe hedefi</span>
        </div>

        <div className="kpi-card kpi-expense">
          <div className="kpi-top">
            <span className="kpi-label">Limit Kapsamındaki Harcama</span>
            <span className="kpi-icon-badge" aria-hidden="true">
              <TrendingDown size={20} />
            </span>
          </div>
          <div className="kpi-value">{formatTl(budgetSummary.totalSpent)}</div>
          <span className="kpi-meta">{selectedMonth} gerçekleşen</span>
        </div>

        <div
          className={`kpi-card ${
            budgetSummary.remaining >= 0 ? 'kpi-income' : 'kpi-expense'
          }`}
        >
          <div className="kpi-top">
            <span className="kpi-label">Kalan Bütçe Payı</span>
            <span className="kpi-icon-badge" aria-hidden="true">
              <Wallet size={20} />
            </span>
          </div>
          <div className="kpi-value">{formatTl(budgetSummary.remaining)}</div>
          <span className="kpi-meta">
            {budgetSummary.remaining >= 0 ? 'Limit dahilinde' : 'Toplam limit aşıldı'}
          </span>
        </div>

        <div
          className={`kpi-card ${
            budgetSummary.alertTotal > 0 ? 'kpi-warning' : 'kpi-income'
          }`}
        >
          <div className="kpi-top">
            <span className="kpi-label">Uyarı / Aşım Durumu</span>
            <span className="kpi-icon-badge" aria-hidden="true">
              {budgetSummary.alertTotal > 0 ? (
                <AlertTriangle size={20} />
              ) : (
                <ShieldCheck size={20} />
              )}
            </span>
          </div>
          <div className="kpi-value">{budgetSummary.alertTotal}</div>
          <span className="kpi-meta">
            {budgetSummary.exceededCount} aşım · {budgetSummary.warningCount} eşik
            uyarısı
          </span>
        </div>
      </section>

      <section className="card">
        <div className="card-header">
          <div className="card-title-group">
            <span className="card-title-icon" aria-hidden="true">
              {editingBudget ? <Pencil size={18} /> : <PlusCircle size={18} />}
            </span>
            <div>
              <h2 className="card-title">
                {editingBudget ? 'Bütçe Limitini Düzenle' : 'Bütçe Limiti Tanımla'}
              </h2>
              <span className="card-subtitle">
                Genel aylık bütçe veya belirli bir gider kategorisi için limit
                belirleyin.
              </span>
            </div>
          </div>
          {editingBudget && (
            <span className="pill-badge pill-info">Düzenleme Modu</span>
          )}
        </div>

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
              {editingBudget ? <Check size={16} /> : <PlusCircle size={16} />}
              <span>
                {submitting
                  ? 'Kaydediliyor...'
                  : editingBudget
                    ? 'Limiti Güncelle'
                    : 'Limiti Kaydet'}
              </span>
            </button>
            {editingBudget && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={handleCancelEdit}
                disabled={submitting}
              >
                <X size={16} />
                <span>İptal</span>
              </button>
            )}
          </div>
        </form>
      </section>

      <section className="card">
        <div className="card-header">
          <div className="card-title-group">
            <span className="card-title-icon" aria-hidden="true">
              <PiggyBank size={18} />
            </span>
            <div>
              <h2 className="card-title">
                Bütçe Gerçekleşme Durumu ({selectedMonth})
              </h2>
              <span className="card-subtitle">
                Her bütçe hedefinin mevcut harcama oranı ve kalan tutarı
              </span>
            </div>
          </div>
        </div>

        {loading ? (
          <div className="empty-state">
            <div className="spinner" aria-hidden="true" />
            <p className="muted-text">Bütçe durumu yükleniyor...</p>
          </div>
        ) : statusItems.length === 0 ? (
          <div className="empty-state">
            <span className="empty-state-icon" aria-hidden="true">
              <PiggyBank size={22} />
            </span>
            <p className="muted-text">
              Bu ay için henüz tanımlanmış bir bütçe limiti bulunmuyor.
            </p>
          </div>
        ) : (
          <div className="budget-list">
            {statusItems.map((item) => {
              const pctNum = Number(item.percentage) || 0;
              const widthPct = Math.min(100, Math.max(0, pctNum));
              const budgetRecord = budgetById.get(item.budget_id);
              const badge = getStatusBadge(item.percentage);
              const diff = (Number(item.limit) || 0) - (Number(item.spent) || 0);

              return (
                <div key={item.budget_id} className="budget-item">
                  <div className="budget-item-top">
                    <div className="budget-title-col">
                      <div className="budget-name-row">
                        <span className="budget-name">{item.category_name}</span>
                        <span className={badge.className}>{badge.label}</span>
                      </div>
                      <span className="budget-numbers">
                        <strong>{formatTl(item.spent)}</strong> /{' '}
                        {formatTl(item.limit)}
                      </span>
                    </div>

                    <div className="row-actions">
                      {budgetRecord && (
                        <button
                          type="button"
                          className="btn btn-small btn-secondary"
                          onClick={() => handleStartEdit(budgetRecord)}
                        >
                          <Pencil size={13} />
                          <span>Düzenle</span>
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-small btn-danger"
                        onClick={() => handleDelete(item.budget_id)}
                        disabled={deletingId === item.budget_id}
                      >
                        <Trash2 size={13} />
                        <span>
                          {deletingId === item.budget_id ? 'Siliniyor...' : 'Sil'}
                        </span>
                      </button>
                    </div>
                  </div>

                  <div className="progress-track">
                    <div
                      className={getProgressBarClass(item.percentage)}
                      style={{ width: `${widthPct}%` }}
                    />
                  </div>

                  <div className="budget-item-foot">
                    <span>Kullanım: %{item.percentage}</span>
                    <span
                      className={
                        diff < 0 ? 'amount-expense' : 'amount-income'
                      }
                      style={{ fontWeight: 600 }}
                    >
                      {diff >= 0
                        ? `Kalan: ${formatTl(diff)}`
                        : `Aşım: ${formatTl(Math.abs(diff))}`}
                    </span>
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
