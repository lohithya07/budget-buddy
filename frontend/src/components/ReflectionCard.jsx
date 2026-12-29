import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, ChevronDown, ChevronUp } from 'lucide-react'
import { useLang, useTranslated } from '../i18n.jsx'
import { formatDay, formatINR } from '../utils/format'

/**
 * One section of the Weekly reflection: a label, a title, the numbers, and the
 * supporting records behind them (plus an optional link to the next step).
 * Title and detail are translated to Telugu by Sarvam Mayura when Telugu is on.
 */
export default function ReflectionCard({
  icon: Icon,
  label,
  color = '#8B82D9',
  tint = '#EDEAFB',
  title,
  detail,
  evidence = [],
  action = null,
  defaultOpen = false,
}) {
  const [open, setOpen] = useState(defaultOpen)
  const { lang, t } = useLang()
  const [translatedTitle, translatedDetail] = useTranslated([title, detail], lang)

  return (
    <article className="card insight">
      <div className="insight-top">
        <span className="badge" style={{ background: tint, color }}>
          {Icon && <Icon size={13} />}
          {t(label)}
        </span>
        {evidence.length > 0 && (
          <span className="card-sub">
            {evidence.length} supporting {evidence.length === 1 ? 'record' : 'records'}
          </span>
        )}
      </div>

      <h3 className="insight-title">{translatedTitle}</h3>
      <p className="insight-detail">{translatedDetail}</p>

      {(evidence.length > 0 || action) && (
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
          {action && (
            <Link to={action.to} className="btn btn-soft btn-sm">
              {action.label} <ArrowRight size={14} />
            </Link>
          )}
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
