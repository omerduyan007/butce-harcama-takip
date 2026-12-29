import { useMemo, useState } from 'react';
import {
  ArrowDownLeft,
  ArrowUpRight,
  ListFilter,
  Pencil,
  ReceiptText,
  Search,
  Trash2,
} from 'lucide-react';

function formatAmount(amount) {
  const num = Number(amount);
  if (Number.isNaN(num)) return amount;
  return num.toLocaleString('tr-TR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export default function TransactionList({
  transactions,
  categories,
  loading,
  deletingId,
  onEdit,
  onDelete,
}) {
  const [searchQuery, setSearchQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState('ALL');
  const [categoryFilter, setCategoryFilter] = useState('ALL');

  const categoryNameMap = useMemo(
    () => new Map(categories.map((cat) => [cat.id, cat.name])),
    [categories],
  );

  const filteredTransactions = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return transactions.filter((tx) => {
      if (typeFilter !== 'ALL' && tx.type !== typeFilter) {
        return false;
      }
      if (categoryFilter === 'UNCATEGORIZED') {
        if (tx.category_id !== null && tx.category_id !== undefined) {
          return false;
        }
      } else if (
        categoryFilter !== 'ALL' &&
        String(tx.category_id) !== categoryFilter
      ) {
        return false;
      }
      if (q) {
        const desc = (tx.description || '').toLowerCase();
        const catName =
          tx.category_id !== null && tx.category_id !== undefined
            ? (categoryNameMap.get(tx.category_id) || '').toLowerCase()
            : 'diğer kategorisiz';
        if (!desc.includes(q) && !catName.includes(q) && !String(tx.amount).includes(q)) {
          return false;
        }
      }
      return true;
    });
  }, [transactions, searchQuery, typeFilter, categoryFilter, categoryNameMap]);

  if (loading) {
    return (
      <section className="card">
        <div className="empty-state">
          <div className="spinner" aria-hidden="true" />
          <p className="muted-text">İşlemler yükleniyor...</p>
        </div>
      </section>
    );
  }

  return (
    <section className="card">
      <div className="card-header">
        <div className="card-title-group">
          <span className="card-title-icon" aria-hidden="true">
            <ReceiptText size={18} />
          </span>
          <div>
            <h2 className="card-title">İşlem Listesi</h2>
            <span className="card-subtitle">
              {filteredTransactions.length} / {transactions.length} işlem gösteriliyor
            </span>
          </div>
        </div>
      </div>

      {transactions.length === 0 ? (
        <div className="empty-state">
          <span className="empty-state-icon" aria-hidden="true">
            <ReceiptText size={22} />
          </span>
          <p className="muted-text">
            Seçilen ay için henüz kayıtlı bir gelir veya gider işlemi bulunmuyor.
          </p>
        </div>
      ) : (
        <>
          <div className="table-toolbar" role="search" aria-label="İşlem Filtreleri">
            <div className="toolbar-search">
              <Search size={16} className="toolbar-search-icon" aria-hidden="true" />
              <input
                type="search"
                className="search-input"
                placeholder="Açıklama, kategori veya tutar ara..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                aria-label="İşlemlerde ara"
              />
            </div>

            <div className="toolbar-filters">
              <div className="filter-pills" role="group" aria-label="Tür filtresi">
                <button
                  type="button"
                  className={`filter-pill-btn ${typeFilter === 'ALL' ? 'active' : ''}`}
                  onClick={() => setTypeFilter('ALL')}
                >
                  Tümü
                </button>
                <button
                  type="button"
                  className={`filter-pill-btn ${typeFilter === 'INCOME' ? 'active' : ''}`}
                  onClick={() => setTypeFilter('INCOME')}
                >
                  Gelir
                </button>
                <button
                  type="button"
                  className={`filter-pill-btn ${typeFilter === 'EXPENSE' ? 'active' : ''}`}
                  onClick={() => setTypeFilter('EXPENSE')}
                >
                  Gider
                </button>
              </div>

              <select
                className="filter-select"
                value={categoryFilter}
                onChange={(e) => setCategoryFilter(e.target.value)}
                aria-label="Kategori filtresi"
              >
                <option value="ALL">Tüm Kategoriler</option>
                <option value="UNCATEGORIZED">Diğer / Kategorisiz</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={String(cat.id)}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {filteredTransactions.length === 0 ? (
            <div className="empty-state">
              <span className="empty-state-icon" aria-hidden="true">
                <ListFilter size={22} />
              </span>
              <p className="muted-text">
                Arama veya filtre kriterlerinize uygun işlem bulunamadı.
              </p>
            </div>
          ) : (
            <div className="table-wrapper">
              <table className="tx-table">
                <thead>
                  <tr>
                    <th>Tarih</th>
                    <th>Kategori</th>
                    <th>Açıklama</th>
                    <th className="align-right">Tutar</th>
                    <th className="align-right">İşlemler</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredTransactions.map((tx) => {
                    const isExpense = tx.type === 'EXPENSE';
                    const categoryLabel =
                      tx.category_id !== null && tx.category_id !== undefined
                        ? categoryNameMap.get(tx.category_id) || 'Diğer / Kategorisiz'
                        : 'Diğer / Kategorisiz';

                    return (
                      <tr key={tx.id}>
                        <td className="tx-date">{tx.transaction_date}</td>
                        <td>
                          <span
                            className={`pill-badge ${
                              isExpense ? 'pill-expense' : 'pill-income'
                            }`}
                          >
                            {isExpense ? (
                              <ArrowDownLeft size={13} />
                            ) : (
                              <ArrowUpRight size={13} />
                            )}
                            {categoryLabel}
                          </span>
                        </td>
                        <td className="tx-desc">{tx.description || '-'}</td>
                        <td
                          className={`align-right amount-cell ${
                            isExpense ? 'amount-expense' : 'amount-income'
                          }`}
                        >
                          {isExpense
                            ? `-${formatAmount(tx.amount)} TL`
                            : `+${formatAmount(tx.amount)} TL`}
                        </td>
                        <td className="align-right">
                          <div className="row-actions">
                            <button
                              type="button"
                              className="btn btn-small btn-secondary"
                              onClick={() => onEdit(tx)}
                            >
                              <Pencil size={13} />
                              <span>Düzenle</span>
                            </button>
                            <button
                              type="button"
                              className="btn btn-small btn-danger"
                              onClick={() => onDelete(tx.id)}
                              disabled={deletingId === tx.id}
                            >
                              <Trash2 size={13} />
                              <span>
                                {deletingId === tx.id ? 'Siliniyor...' : 'Sil'}
                              </span>
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </section>
  );
}
