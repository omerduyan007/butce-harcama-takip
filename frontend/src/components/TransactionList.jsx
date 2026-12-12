export default function TransactionList({
  transactions,
  categories,
  loading,
  deletingId,
  onEdit,
  onDelete,
}) {
  const categoryNameMap = new Map(categories.map((cat) => [cat.id, cat.name]));

  if (loading) {
    return (
      <section className="card">
        <p className="muted-text">İşlemler yükleniyor...</p>
      </section>
    );
  }

  if (transactions.length === 0) {
    return (
      <section className="card">
        <p className="muted-text">
          Seçilen ay için henüz kayıtlı bir gelir veya gider işlemi bulunmuyor.
        </p>
      </section>
    );
  }

  return (
    <section className="card">
      <h2 className="card-title">İşlem Listesi</h2>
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
            {transactions.map((tx) => {
              const isExpense = tx.type === 'EXPENSE';
              const categoryLabel =
                tx.category_id !== null && tx.category_id !== undefined
                  ? categoryNameMap.get(tx.category_id) || 'Diğer / Kategorisiz'
                  : 'Diğer / Kategorisiz';

              return (
                <tr key={tx.id}>
                  <td>{tx.transaction_date}</td>
                  <td>{categoryLabel}</td>
                  <td>{tx.description || '-'}</td>
                  <td
                    className={`align-right amount-cell ${
                      isExpense ? 'amount-expense' : 'amount-income'
                    }`}
                  >
                    {isExpense ? `-${tx.amount} TL` : `+${tx.amount} TL`}
                  </td>
                  <td className="align-right row-actions">
                    <button
                      type="button"
                      className="btn btn-small btn-secondary"
                      onClick={() => onEdit(tx)}
                    >
                      Düzenle
                    </button>
                    <button
                      type="button"
                      className="btn btn-small btn-danger"
                      onClick={() => onDelete(tx.id)}
                      disabled={deletingId === tx.id}
                    >
                      {deletingId === tx.id ? 'Siliniyor...' : 'Sil'}
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}
