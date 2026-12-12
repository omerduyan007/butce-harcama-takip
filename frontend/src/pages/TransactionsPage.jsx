import { useCallback, useEffect, useRef, useState } from 'react';
import { listCategories } from '../api/categories';
import {
  createTransaction,
  deleteTransaction,
  listTransactions,
  updateTransaction,
} from '../api/transactions';
import AlertBannerList from '../components/AlertBannerList';
import CategoryManager from '../components/CategoryManager';
import Layout from '../components/Layout';
import NaturalLanguageEntry from '../components/NaturalLanguageEntry';
import TransactionForm from '../components/TransactionForm';
import TransactionList from '../components/TransactionList';
import { useAuth } from '../context/AuthContext';

function getCurrentMonth() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  return `${year}-${month}`;
}

function getMonthDateRange(monthStr) {
  const [yearStr, monthNumStr] = monthStr.split('-');
  const year = Number(yearStr);
  const month = Number(monthNumStr);
  const lastDay = new Date(year, month, 0).getDate();
  return {
    start_date: `${yearStr}-${monthNumStr}-01`,
    end_date: `${yearStr}-${monthNumStr}-${String(lastDay).padStart(2, '0')}`,
  };
}

export default function TransactionsPage() {
  const { user } = useAuth();
  const manualFormRef = useRef(null);

  const [selectedMonth, setSelectedMonth] = useState(getCurrentMonth);
  const [categories, setCategories] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [editingTransaction, setEditingTransaction] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [error, setError] = useState('');

  const loadData = useCallback(async (monthValue) => {
    setLoading(true);
    setError('');
    try {
      const range = getMonthDateRange(monthValue);
      const [catData, txData] = await Promise.all([
        listCategories(),
        listTransactions(range),
      ]);
      setCategories(catData);
      setTransactions(txData);
    } catch (err) {
      setError(err.message || 'Veriler yüklenirken bir hata oluştu.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData(selectedMonth);
  }, [selectedMonth, loadData]);

  const handleFormSubmit = async (payload) => {
    setSubmitting(true);
    setError('');
    try {
      let saved;
      if (editingTransaction && payload.source !== 'NLP') {
        saved = await updateTransaction(editingTransaction.id, payload);
        setEditingTransaction(null);
      } else {
        saved = await createTransaction(payload);
      }
      if (Array.isArray(saved?.alerts) && saved.alerts.length > 0) {
        setAlerts(saved.alerts);
      }
      await loadData(selectedMonth);
      return true;
    } catch (err) {
      setError(err.message || 'İşlem kaydedilemedi.');
      return false;
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (transactionId) => {
    setDeletingId(transactionId);
    setError('');
    try {
      await deleteTransaction(transactionId);
      if (editingTransaction?.id === transactionId) {
        setEditingTransaction(null);
      }
      await loadData(selectedMonth);
    } catch (err) {
      setError(err.message || 'İşlem silinemedi.');
    } finally {
      setDeletingId(null);
    }
  };

  const handleDismissAlert = (index) => {
    setAlerts((prev) => prev.filter((_, idx) => idx !== index));
  };

  const handleFocusManualForm = () => {
    manualFormRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    const amountInput = manualFormRef.current?.querySelector('#tx-amount');
    amountInput?.focus();
  };

  return (
    <Layout>
      <div className="page-header">
        <h1>Gelir ve Gider İşlemleri</h1>
        <div className="filter-box">
          <label htmlFor="month-filter">Ay Filtresi</label>
          <input
            id="month-filter"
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

      <NaturalLanguageEntry
        aiEnabled={user?.ai_enabled ?? true}
        categories={categories}
        saving={submitting}
        onConfirmSave={handleFormSubmit}
        onFocusManualForm={handleFocusManualForm}
      />

      <div ref={manualFormRef}>
        <AlertBannerList alerts={alerts} onDismiss={handleDismissAlert} />
        <TransactionForm
          categories={categories}
          editingTransaction={editingTransaction}
          submitting={submitting}
          onSubmit={handleFormSubmit}
          onCancelEdit={() => setEditingTransaction(null)}
        />
      </div>

      <TransactionList
        transactions={transactions}
        categories={categories}
        loading={loading}
        deletingId={deletingId}
        onEdit={(tx) => setEditingTransaction(tx)}
        onDelete={handleDelete}
      />

      <CategoryManager
        categories={categories}
        onCategoriesChanged={() => loadData(selectedMonth)}
      />
    </Layout>
  );
}
