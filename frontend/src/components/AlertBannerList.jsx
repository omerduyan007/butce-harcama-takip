import { AlertOctagon, AlertTriangle, ShieldAlert, X } from 'lucide-react';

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

function getAlertIcon(alert) {
  const key = (alert.level || alert.type || '').toUpperCase();
  if (key === 'EXCEEDED') return <AlertOctagon size={18} />;
  if (key === 'ANOMALY') return <ShieldAlert size={18} />;
  return <AlertTriangle size={18} />;
}

export default function AlertBannerList({ alerts, onDismiss }) {
  if (!alerts || alerts.length === 0) {
    return null;
  }

  return (
    <div className="alert-stack" role="status" aria-live="polite">
      {alerts.map((alert, index) => (
        <div
          key={`${alert.type || alert.level || 'alert'}-${index}`}
          className={getAlertClass(alert)}
        >
          <div className="alert-badge-lead">
            <span style={{ flexShrink: 0, marginTop: 2 }}>{getAlertIcon(alert)}</span>
            <div className="alert-badge-content">
              <strong>{getAlertTitle(alert)}:</strong>{' '}
              <span>{alert.message}</span>
            </div>
          </div>
          <button
            type="button"
            className="alert-dismiss-btn"
            aria-label="Uyarıyı kapat"
            onClick={() => onDismiss(index)}
          >
            <X size={16} />
          </button>
        </div>
      ))}
    </div>
  );
}
