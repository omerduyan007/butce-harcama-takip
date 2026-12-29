import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  Activity,
  AlertCircle,
  Calendar,
  PieChart,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  TrendingDown,
  TrendingUp,
  Wallet,
} from 'lucide-react';
import {
  getAnomalies,
  getCategoryBreakdown,
  getForecast,
  getMonthlySummary,
} from '../api/reports';
import Layout from '../components/Layout';

const CHART_COLORS = [
  '#2563EB',
  '#7C3AED',
  '#0EA5E9',
  '#10B981',
  '#F59E0B',
  '#EF4444',
  '#EC4899',
  '#14B8A6',
  '#6366F1',
  '#F97316',
];

function getCurrentMonth() {
  const now = new Date();
  const year = now.getFullYear();
  const month = String(now.getMonth() + 1).padStart(2, '0');
  return `${year}-${month}`;
}

function formatTl(value) {
  const num = Number(value) || 0;
  return `${num.toLocaleString('tr-TR', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })} TL`;
}

export default function ReportsPage() {
  const [selectedMonth, setSelectedMonth] = useState(getCurrentMonth);
  const [summary, setSummary] = useState(null);
  const [breakdown, setBreakdown] = useState(null);
  const [forecast, setForecast] = useState(null);
  const [anomalies, setAnomalies] = useState([]);
  const [hoveredIdx, setHoveredIdx] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadReports = useCallback(async (monthValue) => {
    setLoading(true);
    setError('');
    setHoveredIdx(null);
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

  const ratioStats = useMemo(() => {
    if (!summary) return null;
    const income = Math.max(0, Number(summary.total_income_tl) || 0);
    const expense = Math.max(0, Number(summary.total_expense_tl) || 0);
    const total = income + expense;
    if (total === 0) {
      return { incomePct: 0, expensePct: 0, hasData: false };
    }
    const incomePct = (income / total) * 100;
    const expensePct = (expense / total) * 100;
    return {
      incomePct: Number(incomePct.toFixed(1)),
      expensePct: Number(expensePct.toFixed(1)),
      hasData: true,
    };
  }, [summary]);

  const donutSegments = useMemo(() => {
    if (!breakdown || !Array.isArray(breakdown.items) || breakdown.items.length === 0) {
      return [];
    }
    const radius = 84;
    const circumference = 2 * Math.PI * radius;
    let cumulativePct = 0;

    return breakdown.items.map((item, idx) => {
      const pct = Math.max(0, Number(item.percentage) || 0);
      const length = (pct / 100) * circumference;
      const offset = (cumulativePct / 100) * circumference;
      cumulativePct += pct;
      return {
        ...item,
        color: CHART_COLORS[idx % CHART_COLORS.length],
        dashArray: `${length} ${circumference}`,
        dashOffset: -offset,
      };
    });
  }, [breakdown]);

  const activeDonutItem =
    hoveredIdx !== null && donutSegments[hoveredIdx]
      ? donutSegments[hoveredIdx]
      : null;

  return (
    <Layout>
      <div className="page-header">
        <div className="page-header-text">
          <h1>Raporlar ve Analiz</h1>
          <p className="page-subtitle">
            {selectedMonth} dönemi finansal özeti, kategori dağılımı ve akıllı
            harcama analizi.
          </p>
        </div>
        <div className="filter-box">
          <label htmlFor="report-month">Ay Seçimi</label>
          <div className="month-input-wrap">
            <Calendar size={16} className="month-input-icon" aria-hidden="true" />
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
      </div>

      {error && (
        <div className="alert alert-error">
          <AlertCircle size={18} style={{ flexShrink: 0 }} />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <section className="card">
          <div className="empty-state">
            <div className="spinner" aria-hidden="true" />
            <p className="muted-text">Rapor verileri yükleniyor...</p>
          </div>
        </section>
      ) : (
        <>
          {summary && (
            <section className="kpi-grid" aria-label="Aylık Finansal Özet">
              <div className="kpi-card kpi-income">
                <div className="kpi-top">
                  <span className="kpi-label">Toplam Gelir</span>
                  <span className="kpi-icon-badge" aria-hidden="true">
                    <TrendingUp size={20} />
                  </span>
                </div>
                <div className="kpi-value">{formatTl(summary.total_income_tl)}</div>
                <span className="kpi-meta">{selectedMonth} toplam geliri</span>
              </div>

              <div className="kpi-card kpi-expense">
                <div className="kpi-top">
                  <span className="kpi-label">Toplam Gider</span>
                  <span className="kpi-icon-badge" aria-hidden="true">
                    <TrendingDown size={20} />
                  </span>
                </div>
                <div className="kpi-value">{formatTl(summary.total_expense_tl)}</div>
                <span className="kpi-meta">{selectedMonth} toplam gideri</span>
              </div>

              <div className="kpi-card kpi-balance">
                <div className="kpi-top">
                  <span className="kpi-label">Net Bakiye</span>
                  <span className="kpi-icon-badge" aria-hidden="true">
                    <Wallet size={20} />
                  </span>
                </div>
                <div className="kpi-value">{formatTl(summary.net_tl)}</div>
                <span className="kpi-meta">Gelir − Gider net sonucu</span>
              </div>

              <div className="kpi-card kpi-ai">
                <div className="kpi-top">
                  <span className="kpi-label">Gelecek Ay Tahmini</span>
                  <span className="kpi-icon-badge" aria-hidden="true">
                    <Sparkles size={20} />
                  </span>
                </div>
                <div className="kpi-value">
                  {forecast ? formatTl(forecast.predicted_amount_tl) : '0,00 TL'}
                </div>
                <span className="kpi-meta">
                  {forecast
                    ? `Son ${forecast.months_used} ay ortalaması`
                    : 'Tahmin verisi'}
                </span>
              </div>
            </section>
          )}

          {summary && ratioStats?.hasData && (
            <section className="card">
              <div className="card-header">
                <div className="card-title-group">
                  <span className="card-title-icon" aria-hidden="true">
                    <Activity size={18} />
                  </span>
                  <div>
                    <h2 className="card-title">Gelir / Gider Dengesi</h2>
                    <span className="card-subtitle">
                      Seçili aydaki toplam nakit akışı içindeki gelir ve gider payı
                    </span>
                  </div>
                </div>
              </div>

              <div
                className="ratio-card-bar"
                role="img"
                aria-label={`Gelir yüzde ${ratioStats.incomePct}, Gider yüzde ${ratioStats.expensePct}`}
              >
                {ratioStats.incomePct > 0 && (
                  <div
                    className="ratio-segment-income"
                    style={{ width: `${ratioStats.incomePct}%` }}
                  />
                )}
                {ratioStats.expensePct > 0 && (
                  <div
                    className="ratio-segment-expense"
                    style={{ width: `${ratioStats.expensePct}%` }}
                  />
                )}
              </div>

              <div className="ratio-legend">
                <span className="ratio-legend-item">
                  <span className="category-dot dot-income" />
                  <span>
                    Gelir: <strong>%{ratioStats.incomePct}</strong> (
                    {formatTl(summary.total_income_tl)})
                  </span>
                </span>
                <span className="ratio-legend-item">
                  <span className="category-dot dot-expense" />
                  <span>
                    Gider: <strong>%{ratioStats.expensePct}</strong> (
                    {formatTl(summary.total_expense_tl)})
                  </span>
                </span>
              </div>
            </section>
          )}

          <section className="card">
            <div className="card-header">
              <div className="card-title-group">
                <span className="card-title-icon" aria-hidden="true">
                  <PieChart size={18} />
                </span>
                <div>
                  <h2 className="card-title">
                    Kategori Dağılımı ({selectedMonth})
                  </h2>
                  <span className="card-subtitle">
                    Giderlerin kategorilere göre payı ve tutar karşılaştırması
                  </span>
                </div>
              </div>
              {breakdown && (
                <span className="pill-badge pill-expense tabular-nums">
                  Toplam Gider: {formatTl(breakdown.total_expense_tl)}
                </span>
              )}
            </div>

            {!breakdown || breakdown.items.length === 0 ? (
              <div className="empty-state">
                <span className="empty-state-icon" aria-hidden="true">
                  <PieChart size={22} />
                </span>
                <p className="muted-text">
                  Seçilen ay için gider kaydı bulunmuyor.
                </p>
              </div>
            ) : (
              <div className="charts-split-grid">
                <div className="donut-wrapper">
                  <svg
                    viewBox="0 0 220 220"
                    className="donut-svg"
                    role="img"
                    aria-label="Kategori harcama dağılımı halka grafiği"
                  >
                    <circle
                      cx="110"
                      cy="110"
                      r="84"
                      fill="none"
                      stroke="var(--border)"
                      strokeWidth="24"
                    />
                    {donutSegments.map((seg, idx) => {
                      const isActive = hoveredIdx === idx;
                      const isDimmed = hoveredIdx !== null && hoveredIdx !== idx;
                      return (
                        <circle
                          key={`${seg.category_id ?? 'uncategorized'}-${seg.category_name}`}
                          cx="110"
                          cy="110"
                          r="84"
                          fill="none"
                          stroke={seg.color}
                          strokeWidth={isActive ? 29 : 24}
                          strokeDasharray={seg.dashArray}
                          strokeDashoffset={seg.dashOffset}
                          opacity={isDimmed ? 0.38 : 1}
                          className="donut-segment"
                          onMouseEnter={() => setHoveredIdx(idx)}
                          onMouseLeave={() => setHoveredIdx(null)}
                        />
                      );
                    })}
                  </svg>
                  <div className="donut-center">
                    <span className="donut-center-label">
                      {activeDonutItem
                        ? activeDonutItem.category_name
                        : 'Toplam Gider'}
                    </span>
                    <span className="donut-center-value">
                      {activeDonutItem
                        ? formatTl(activeDonutItem.total_tl)
                        : formatTl(breakdown.total_expense_tl)}
                    </span>
                    <span className="donut-center-pct">
                      {activeDonutItem
                        ? `%${activeDonutItem.percentage}`
                        : `${breakdown.items.length} kategori`}
                    </span>
                  </div>
                </div>

                <div className="bar-chart-list">
                  {donutSegments.map((item, idx) => {
                    const widthPct = Math.min(
                      100,
                      Math.max(0, Number(item.percentage) || 0),
                    );
                    return (
                      <div
                        key={`${item.category_id ?? 'uncategorized'}-${item.category_name}`}
                        className={`bar-chart-row ${
                          hoveredIdx === idx ? 'highlighted' : ''
                        }`}
                        onMouseEnter={() => setHoveredIdx(idx)}
                        onMouseLeave={() => setHoveredIdx(null)}
                      >
                        <div className="bar-chart-labels">
                          <span className="bar-cat-name">
                            <span
                              className="bar-color-dot"
                              style={{ backgroundColor: item.color }}
                              aria-hidden="true"
                            />
                            <span>{item.category_name}</span>
                          </span>
                          <span className="bar-cat-val">
                            <strong>{formatTl(item.total_tl)}</strong> (%
                            {item.percentage})
                          </span>
                        </div>
                        <div className="bar-chart-track">
                          <div
                            className="bar-chart-fill"
                            style={{
                              width: `${widthPct}%`,
                              backgroundColor: item.color,
                            }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </section>

          <section className="card">
            <div className="card-header">
              <div className="card-title-group">
                <span className="card-title-icon icon-ai" aria-hidden="true">
                  <Sparkles size={18} />
                </span>
                <div>
                  <h2 className="card-title">Akıllı Analiz ve Anomali Tespiti</h2>
                  <span className="card-subtitle">
                    Hareketli ortalama tahmini ve olağandışı harcama uyarıları
                  </span>
                </div>
              </div>
              <span className="pill-badge pill-ai">
                <Sparkles size={13} />
                Analitik Motor
              </span>
            </div>

            <div className="analysis-grid">
              <div className="analysis-forecast-card">
                <span className="kpi-label">Gelecek ay tahmini harcama</span>
                <strong className="analysis-forecast-value">
                  {forecast ? formatTl(forecast.predicted_amount_tl) : '0,00 TL'}
                </strong>
                {forecast && (
                  <span className="muted-text">
                    Son {forecast.months_used} ayın hareketli ortalaması esas
                    alındı.
                  </span>
                )}
              </div>

              <div>
                <h3 className="subsection-title">
                  <ShieldAlert size={17} style={{ color: 'var(--anomaly)' }} />
                  <span>Anormal Giderler ({selectedMonth})</span>
                </h3>
                {anomalies.length === 0 ? (
                  <div
                    className="empty-state"
                    style={{
                      padding: '1.25rem',
                      backgroundColor: 'var(--surface-subtle)',
                      borderRadius: 12,
                      border: '1px solid var(--border)',
                    }}
                  >
                    <ShieldCheck size={24} style={{ color: 'var(--income)' }} />
                    <p className="muted-text">Anormal harcama yok</p>
                  </div>
                ) : (
                  <ul className="anomaly-list">
                    {anomalies.map((item) => (
                      <li key={item.transaction_id} className="anomaly-item">
                        <div className="anomaly-item-top">
                          <div>
                            <strong>{item.category_name}</strong>
                            <span className="muted-text">
                              {' '}
                              · {item.transaction_date}
                              {item.description ? ` · ${item.description}` : ''}
                            </span>
                          </div>
                          <span className="anomaly-amount">
                            {formatTl(item.amount_tl)}
                          </span>
                        </div>
                        <div className="muted-text">{item.reason}</div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </section>
        </>
      )}
    </Layout>
  );
}
