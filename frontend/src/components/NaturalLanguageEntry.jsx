import { useMemo, useState } from 'react';
import {
  AlertCircle,
  AlertTriangle,
  Bot,
  Check,
  Sparkles,
  Wand2,
  X,
} from 'lucide-react';
import { parseTransactionText } from '../api/ai';

export default function NaturalLanguageEntry({
  aiEnabled,
  categories,
  saving,
  onConfirmSave,
  onFocusManualForm,
}) {
  const [text, setText] = useState('');
  const [parsing, setParsing] = useState(false);
  const [error, setError] = useState('');
  const [isAiBlocked, setIsAiBlocked] = useState(false);
  const [preview, setPreview] = useState(null);

  const filteredCategories = useMemo(() => {
    if (!preview) return [];
    return categories.filter((cat) => cat.type === preview.type);
  }, [categories, preview]);

  const handleParse = async (event) => {
    event.preventDefault();
    if (!aiEnabled || !text.trim()) return;

    setParsing(true);
    setError('');
    setIsAiBlocked(false);

    try {
      const data = await parseTransactionText(text.trim());
      setPreview({
        amount: String(data.amount_tl),
        type: data.type || 'EXPENSE',
        category_id:
          data.category_id !== null && data.category_id !== undefined
            ? String(data.category_id)
            : '',
        date: data.date || '',
        description: data.description || '',
        parsed_by: data.parsed_by,
        warnings: Array.isArray(data.warnings) ? data.warnings : [],
      });
    } catch (err) {
      setPreview(null);
      if (err.status === 403) {
        setIsAiBlocked(true);
        setError(err.message);
      } else {
        setError(err.message || 'Metin ayrıştırılamadı.');
      }
    } finally {
      setParsing(false);
    }
  };

  const handlePreviewTypeChange = (nextType) => {
    setPreview((prev) => {
      if (!prev) return null;
      const validCat = categories.some(
        (cat) => String(cat.id) === prev.category_id && cat.type === nextType,
      );
      return {
        ...prev,
        type: nextType,
        category_id: validCat ? prev.category_id : '',
      };
    });
  };

  const handleConfirm = async (event) => {
    event.preventDefault();
    if (!preview) return;

    const normalizedAmount = preview.amount.trim().replace(',', '.');
    if (!normalizedAmount || !/^\d+(?:\.\d{1,2})?$/.test(normalizedAmount)) {
      setError('Lütfen en fazla 2 ondalık basamaklı geçerli bir TL tutarı girin.');
      return;
    }

    const succeeded = await onConfirmSave({
      type: preview.type,
      amount: normalizedAmount,
      category_id: preview.category_id ? Number(preview.category_id) : null,
      transaction_date: preview.date || null,
      description: preview.description.trim(),
      source: 'NLP',
    });

    if (succeeded) {
      setPreview(null);
      setText('');
      setError('');
    }
  };

  const handleCancel = () => {
    setPreview(null);
    setError('');
  };

  return (
    <section className={`card ${aiEnabled ? 'card-ai' : 'card-disabled'}`}>
      <div className="card-header">
        <div className="card-title-group">
          <span className="card-title-icon icon-ai" aria-hidden="true">
            <Sparkles size={18} />
          </span>
          <div>
            <h2 className="card-title">Doğal Dille Ekle</h2>
            <span className="card-subtitle">
              Harcama veya gelirinizi günlük cümleyle yazın, AI ayrıştırsın.
            </span>
          </div>
        </div>
        {aiEnabled ? (
          <span className="pill-badge pill-ai">
            <Bot size={13} />
            AI Destekli
          </span>
        ) : (
          <span className="pill-badge pill-muted">AI Kapalı</span>
        )}
      </div>

      {!aiEnabled && (
        <p className="nlp-disabled-note">
          Yapay zekâ özellikleri kapalı. Sol menüden etkinleştirebilir veya
          aşağıdaki manuel formu kullanabilirsiniz.
        </p>
      )}

      <form onSubmit={handleParse} className="nlp-input-row">
        <div className="nlp-input-wrap">
          <Wand2 size={17} className="nlp-input-icon" aria-hidden="true" />
          <input
            type="text"
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder='Örn. "dün markette 250 TL harcadım"'
            disabled={!aiEnabled || parsing}
            maxLength={500}
          />
        </div>
        <button
          type="submit"
          className="btn btn-ai"
          disabled={!aiEnabled || parsing || !text.trim()}
        >
          <Sparkles size={16} />
          <span>{parsing ? 'Ayrıştırılıyor...' : 'Ayrıştır'}</span>
        </button>
      </form>

      {error && (
        <div className="alert alert-error nlp-error">
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: '0.5rem' }}>
            <AlertCircle size={17} style={{ flexShrink: 0 }} />
            <span>{error}</span>
          </span>
          {isAiBlocked && typeof onFocusManualForm === 'function' && (
            <button
              type="button"
              className="btn btn-small btn-secondary"
              onClick={onFocusManualForm}
            >
              Manuel Forma Git
            </button>
          )}
        </div>
      )}

      {preview && (
        <form onSubmit={handleConfirm} className="preview-card">
          <div className="preview-header">
            <strong>Önizleme (Onayınız olmadan kaydedilmez)</strong>
            <span className="pill-badge pill-ai">
              <Bot size={13} />
              {preview.parsed_by === 'gemini'
                ? 'Ayrıştıran: Gemini'
                : 'Ayrıştıran: Kural tabanlı'}
            </span>
          </div>

          {preview.warnings.length > 0 && (
            <div className="alert-badge alert-warning">
              <div className="alert-badge-lead">
                <AlertTriangle size={17} style={{ flexShrink: 0, marginTop: 2 }} />
                <div className="alert-badge-content">
                  {preview.warnings.map((w, idx) => (
                    <div key={idx}>{w}</div>
                  ))}
                </div>
              </div>
            </div>
          )}

          <div className="form-grid">
            <div className="form-field">
              <label htmlFor="nlp-type">Tür</label>
              <select
                id="nlp-type"
                value={preview.type}
                onChange={(e) => handlePreviewTypeChange(e.target.value)}
              >
                <option value="EXPENSE">Gider</option>
                <option value="INCOME">Gelir</option>
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="nlp-amount">Tutar (TL)</label>
              <input
                id="nlp-amount"
                type="text"
                inputMode="decimal"
                value={preview.amount}
                onChange={(e) =>
                  setPreview((prev) => ({ ...prev, amount: e.target.value }))
                }
                required
              />
            </div>

            <div className="form-field">
              <label htmlFor="nlp-category">Kategori</label>
              <select
                id="nlp-category"
                value={preview.category_id}
                onChange={(e) =>
                  setPreview((prev) => ({ ...prev, category_id: e.target.value }))
                }
              >
                <option value="">Diğer / Kategorisiz</option>
                {filteredCategories.map((cat) => (
                  <option key={cat.id} value={String(cat.id)}>
                    {cat.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="nlp-date">Tarih</label>
              <input
                id="nlp-date"
                type="date"
                value={preview.date}
                onChange={(e) =>
                  setPreview((prev) => ({ ...prev, date: e.target.value }))
                }
              />
            </div>

            <div className="form-field form-field-wide">
              <label htmlFor="nlp-desc">Açıklama</label>
              <input
                id="nlp-desc"
                type="text"
                maxLength={500}
                value={preview.description}
                onChange={(e) =>
                  setPreview((prev) => ({ ...prev, description: e.target.value }))
                }
              />
            </div>
          </div>

          <div className="form-actions">
            <button type="submit" className="btn btn-ai" disabled={saving}>
              <Check size={16} />
              <span>{saving ? 'Kaydediliyor...' : 'Onayla ve Kaydet'}</span>
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={handleCancel}
              disabled={saving}
            >
              <X size={16} />
              <span>İptal</span>
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
