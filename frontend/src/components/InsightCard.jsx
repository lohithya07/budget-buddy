import { useState } from 'react'
import { ChevronDown, ChevronUp, Lightbulb, Repeat, Sparkles, TrendingUp } from 'lucide-react'
import { INSIGHT_META } from '../theme'
import { api } from '../services/api'
import { useLang, useTranslated } from '../i18n.jsx'
import { formatDay, formatINR } from '../utils/format'

const ICONS = { recurring: Repeat, change: TrendingUp, positive: Sparkles, empty: Lightbulb }

export default function InsightCard({ insight, defaultOpen = false }) {
  const [open, setOpen] = useState(defaultOpen)
  const [explained, setExplained] = useState(null)
  const [explaining, setExplaining] = useState(false)
  const { lang, t } = useLang()

  // Insight text is translated to Telugu by Sarvam Mayura when Telugu is chosen.
  const [title, detail, why] = useTranslated(
    [insight.title, insight.detail, insight.why_it_matters || ''],
    lang,
  )

  const meta = INSIGHT_META[insight.type] || INSIGHT_META.empty
  const Icon = ICONS[insight.type] || Lightbulb
  const evidence = insight.evidence || []

  const askSarvam = async () => {
    setExplaining(true)
    try {
      const res = await api.explain({
        title: insight.title,
        detail: insight.detail,
        why_it_matters: insight.why_it_matters || null,
        metric: insight.metric || {},
        language: lang === 'te' ? 'te-IN' : 'en-IN',
      })
      setExplained(res)
    } catch (err) {
      setExplained({ explanation: '', source: 'error', notice: err.message })
    } finally {
      setExplaining(false)
    }
  }

  return (
    <article className="card insight">
      <div className="insight-top">
        <span className="badge" style={{ background: meta.tint, color: meta.color }}>
          <Icon size={13} />
          {t(meta.label)}
        </span>
        {evidence.length > 0 && (
          <span className="card-sub">
            {evidence.length} supporting {evidence.length === 1 ? 'record' : 'records'}
          </span>
        )}
      </div>

      <h3 className="insight-title">{title}</h3>
      <p className="insight-detail">{detail}</p>
      {why && <p className="insight-why">{why}</p>}

      <div className="reflection-actions">
        {evidence.length > 0 && (
          <button
            type="button"
            className="evidence-toggle"
            onClick={() => setOpen((value) => !value)}
            aria-expanded={open}
          >
            {open ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
            {open ? t('Hide supporting records') : t('Show supporting records')}
          </button>
        )}
        <button
          type="button"
          className="btn btn-soft btn-sm"
          onClick={askSarvam}
          disabled={explaining}
        >
          <Sparkles size={14} /> {explaining ? '…' : t('Explain with Sarvam')}
        </button>
      </div>

      {explained && (
        <div className={`explain-box${explained.source === 'error' ? ' error' : ''}`}>
          <span className="badge badge-lav">
            {explained.source === 'sarvam'
              ? `Sarvam-105B${explained.model ? ` · ${explained.model}` : ''}`
              : explained.source === 'error'
                ? 'Not available'
                : 'Calculated'}
          </span>
          {explained.explanation && <p className="explain-text">{explained.explanation}</p>}
          {explained.notice && <p className="card-sub">{explained.notice}</p>}
        </div>
      )}

      {open && evidence.length > 0 && (
        <div className="evidence-list">
          {evidence.map((tx) => (
            <div className="evidence-row" key={tx.id}>
              <strong>{tx.description}</strong>
              <span>
                {formatDay(tx.occurred_on, { relative: false })} · {formatINR(tx.amount)}
              </span>
            </div>
          ))}
        </div>
      )}
    </article>
  )
}
