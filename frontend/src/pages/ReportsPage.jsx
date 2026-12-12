import { useCallback, useEffect, useState } from 'react';
import {
  getAnomalies,
  getCategoryBreakdown,
  getForecast,
  getMonthlySummary,
} from '../api/reports';
import Layout from '../components/Layout';

function getCurrentMonth() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  return `${year}-${month}`;
}

export default function ReportsPage() {
  const [selectedMonth, setSelectedMonth] = useState(getCurrentMonth);
  const [summary, setSummary] = useState(null);
  const [breakdown, setBreakdown] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadReports = useCallback(async (monthValue) => {
    setLoading(true);
    setError('');
    try {
      const [summaryData, breakdownData, forecastData, anomalyData] =
        await Promise.all([
          getMonthlySummary(monthValue),
          getCategoryBreakdown(monthValue),
          getForecast(),
          getAnomalies(monthValue),
        ]);
      setSummary(summaryData);
      setBreakdown(breakdownData);
      setForecast(forecastData);
      setAnomalies(Array.isArray(anomalyData) ? anomalyData : []);
    } catch (err) {
      setError(err.message || 'Rapor verileri yüklenemedi.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReports(selectedMonth);
  }, [selectedMonth, loadReports]);

  return (
    <Layout>
      <div className="page-header">
        <h1>Raporlar ve Analiz</h1>
        <div className="filter-box">
          <label htmlFor="report-month">Ay Seçimi</label>
          <input
            id="report-month"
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

      {loading ? (
        <section className="card">
          <p className="muted-text">Rapor verileri yükleniyor...</p>
        </section>
      ) : (
        <>
          {summary && (
            <section className="summary-grid">
              <div className="card summary-box">
                <span className="summary-label">Toplam Gelir</span>
                <strong className="summary-value amount-income">
                  {summary.total_income_tl} TL
                </strong>
              </div>
              <div className="card summary-box">
                <span className="summary-label">Toplam Gider</span>
                <strong className="summary-value amount-expense">
                  {summary.total_expense_tl} TL
                </strong>
              </div>
              <div className="card summary-box">
                <span className="summary-label">Net Bakiye</span>
                <strong className="summary-value">
                  {summary.net_tl} TL
                </strong>
              </div>
            </section>
          )}

          <section className="card">
            <div className="breakdown-header">
              <h2 className="card-title">Kategori Dağılımı ({selectedMonth})</h2>
              {breakdown && (
                <span className="muted-text">
                  Toplam Gider: {breakdown.total_expense_tl} TL
                </span>
              )}
            </div>

            {!breakdown || breakdown.items.length === 0 ? (
              <p className="muted-text">
                Seçilen ay için gider kaydı bulunmuyor.
              </p>
            ) : (
              <div className="bar-chart-list">
                {breakdown.items.map((item) => {
                  const widthPct = Math.min(100, Math.max(0, Number(item.percentage)));
                  return (
                    <div
                      key={`${item.category_id ?? 'uncategorized'}-${item.category_name}`}
                      className="bar-chart-row"
                    >
                      <div className="bar-chart-labels">
                        <span>{item.category_name}</span>
                        <span>
                          {item.total_tl} TL (%{item.percentage})
                        </span>
                      </div>
                      <div className="bar-chart-track">
                        <div
                          className="bar-chart-fill"
                          style={{ width: `${widthPct}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          <section className="card">
            <h2 className="card-title">Analiz</h2>

            <div className="analysis-forecast">
              <span className="summary-label">Gelecek ay tahmini harcama</span>
              <strong className="analysis-forecast-value">
                {forecast ? `${forecast.predicted_amount_tl} TL` : '0.00 TL'}
              </strong>
              {forecast && (
                <span className="muted-text">
                  Son {forecast.months_used} ayın hareketli ortalaması esas alındı.
                </span>
              )}
            </div>

            <h3 className="subsection-title">
              Anormal Giderler ({selectedMonth})
            </h3>
            {anomalies.length === 0 ? (
              <p className="muted-text">Anormal harcama yok</p>
            ) : (
              <ul className="anomaly-list">
                {anomalies.map((item) => (
                  <li key={item.transaction_id} className="anomaly-item">
                    <div>
                      <strong>{item.category_name}</strong> — {item.amount_tl} TL (
                      {item.transaction_date})
                      {item.description ? ` · ${item.description}` : ''}
                    </div>
                    <div className="muted-text">{item.reason}</div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </Layout>
  );
}
