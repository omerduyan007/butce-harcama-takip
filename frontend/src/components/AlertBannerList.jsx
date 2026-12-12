function getAlertClass(alert) {
  const key = (alert.level || alert.type || '').toUpperCase();
  if (key === 'EXCEEDED') return 'alert-badge alert-exceeded';
  if (key === 'ANOMALY') return 'alert-badge alert-anomaly';
  return 'alert-badge alert-warning';
}

function getAlertTitle(alert) {
  const key = (alert.level || alert.type || '').toUpperCase();
  if (key === 'EXCEEDED') return 'Bütçe Aşımı';
  if (key === 'ANOMALY') return 'Anormal Harcama';
  return 'Bütçe Uyarısı';
}

export default function AlertBannerList({ alerts, onDismiss }) {
  if (!alerts || alerts.length === 0) {
    return null;
  }

  return (
    <div className="alert-stack" role="status" aria-live="polite">
      {alerts.map((alert, index) => (
        <div key={`${alert.type || alert.level || 'alert'}-${index}`} className={getAlertClass(alert)}>
          <div className="alert-badge-content">
            <strong>{getAlertTitle(alert)}:</strong>{' '}
            <span>{alert.message}</span>
          </div>
          <button
            type="button"
            className="alert-dismiss-btn"
            aria-label="Uyarıyı kapat"
            onClick={() => onDismiss(index)}
          >
            ×
          </button>
        </div>
      ))}
    </div>
  );
}
