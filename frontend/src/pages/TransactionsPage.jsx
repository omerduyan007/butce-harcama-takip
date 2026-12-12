import { useCallback, useEffect, useState } from 'react';
import { listCategories } from '../api/categories';
import {
  createTransaction,
  deleteTransaction,
  listTransactions,
  updateTransaction,
} from '../api/transactions';
import Layout from '../components/Layout';
import TransactionForm from '../components/TransactionForm';
import TransactionList from '../components/TransactionList';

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
  const [selectedMonth, setSelectedMonth] = useState(getCurrentMonth);
  const [categories, setCategories] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [editingTransaction, setEditingTransaction] = useState(null);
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
      if (editingTransaction) {
        await updateTransaction(editingTransaction.id, payload);
        setEditingTransaction(null);
      } else {
        await createTransaction(payload);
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

      <TransactionForm
        categories={categories}
        editingTransaction={editingTransaction}
        submitting={submitting}
        onSubmit={handleFormSubmit}
        onCancelEdit={() => setEditingTransaction(null)}
      />

      <TransactionList
        transactions={transactions}
        categories={categories}
        loading={loading}
        deletingId={deletingId}
        onEdit={(tx) => setEditingTransaction(tx)}
        onDelete={handleDelete}
      />
    </Layout>
  );
}
