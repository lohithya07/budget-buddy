import { useCallback, useEffect, useState } from 'react'
import {
  Check,
  Database,
  Languages,
  Server,
  ShieldCheck,
  Sparkles,
  Trash2,
  User,
  Wallet,
} from 'lucide-react'
import { api } from '../services/api'
import { useToast } from '../components/Toast'
import ConfirmDialog from '../components/Modal'
import { LANGS, useLang } from '../i18n.jsx'
import { buildStamp } from '../utils/format'

export default function Settings() {
  const [health, setHealth] = useState(null)
  const [count, setCount] = useState(null)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const { lang, setLang, t } = useLang()
  const { push } = useToast()

  const load = useCallback(async () => {
    try {
      const [healthData, list] = await Promise.all([
        api.health(),
        api.listTransactions({ limit: 1 }),
      ])
      setHealth(healthData)
      setCount(list.total)
    } catch {
      // The cards below simply show what is known; the dashboard surfaces outages.
    }
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const clearAll = async () => {
    setBusy(true)
    try {
      const res = await api.clearTransactions()
      push(`Cleared ${res.deleted} ${res.deleted === 1 ? 'record' : 'records'}`)
      setConfirmOpen(false)
      setCount(0)
    } catch (err) {
      push(err.message, { error: true })
    } finally {
      setBusy(false)
    }
  }

  const ai = health?.ai

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <p className="eyebrow">{t('Settings')}</p>
          <h1>{t('Your space, your rules')}</h1>
          <p className="sub">{t('What Budget Buddy uses, what it stores, and how to clear it.')}</p>
        </div>
      </header>

      <div className="stack">
        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">Sarvam AI products</div>
              <div className="card-sub">Every AI feature runs on a Sarvam product — all called from the backend</div>
            </div>
            <span className={`badge ${ai?.configured ? 'badge-mint' : 'badge-amber'}`}>
              {ai ? (ai.configured ? 'Sarvam AI connected' : 'No API key yet') : 'Checking…'}
            </span>
          </div>

          {(health?.products || []).map((product) => (
            <div className="setting-row" key={product.id}>
              <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
                <Sparkles size={18} style={{ color: 'var(--lavender-2)', marginTop: 2 }} />
                <div>
                  <h4>
                    {product.name} <span className="card-sub">· {product.model}</span>
                  </h4>
                  <p>{product.use}</p>
                </div>
              </div>
              <span className={`badge ${ai?.configured ? 'badge-mint' : 'badge-grey'}`}>
                {ai?.configured ? 'Active' : 'Needs a key'}
              </span>
            </div>
          ))}

          {ai && !ai.configured && (
            <p className="card-sub" style={{ marginTop: 12 }}>
              Add SARVAM_API_KEY to backend/.env (or the host's environment variables) and restart
              to switch on voice, Telugu translation and read-aloud. Text parsing already works
              with the built-in offline parser.
            </p>
          )}
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">Language</div>
              <div className="card-sub">
                The interface language — Telugu insight text comes from Sarvam Mayura
              </div>
            </div>
            <Languages size={18} style={{ color: 'var(--muted)' }} />
          </div>
          <div className="setting-row">
            <div>
              <h4>{lang === 'te' ? 'తెలుగు' : 'English'}</h4>
              <p>
                {lang === 'te'
                  ? 'Telugu: navigation, page titles and labels are translated, and the Money Mirror / Weekly reflection text is translated by Sarvam Mayura when a key is set. Some labels stay in English.'
                  : 'English. Switch to తెలుగు for Telugu navigation and labels, with Money Mirror text translated by Sarvam Mayura.'}
              </p>
            </div>
            <div className="segmented" role="group" aria-label="Interface language">
              {LANGS.map((option) => (
                <button
                  key={option.code}
                  type="button"
                  className={`seg-btn${lang === option.code ? ' active' : ''}`}
                  aria-pressed={lang === option.code}
                  onClick={() => setLang(option.code)}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">Your data</div>
              <div className="card-sub">Everything lives in a local SQLite file on your machine</div>
            </div>
            <Database size={18} style={{ color: 'var(--muted)' }} />
          </div>

          <div className="setting-row">
            <div>
              <h4>
                {count === null ? 'Reading…' : `${count} ${count === 1 ? 'record' : 'records'} stored`}
              </h4>
              <p>
                Clearing removes every recorded expense and cannot be undone. Your savings goals
                and monthly plans are kept.
              </p>
            </div>
            <button
              type="button"
              className="btn btn-danger"
              onClick={() => setConfirmOpen(true)}
              disabled={count === 0}
            >
              <Trash2 size={16} /> Clear all transactions
            </button>
          </div>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">Privacy</div>
              <div className="card-sub">How Budget Buddy handles what you tell it</div>
            </div>
            <ShieldCheck size={18} style={{ color: 'var(--muted)' }} />
          </div>
          <ul className="privacy-list">
            <li>
              <Check size={15} />
              <span>No bank credentials, card numbers or payment details are ever asked for.</span>
            </li>
            <li>
              <Check size={15} />
              <span>
                Your Sarvam API key stays in backend/.env on the server and is never sent to the
                browser.
              </span>
            </li>
            <li>
              <Check size={15} />
              <span>
                When AI parsing is on, the sentence you type (not your transaction history) is sent
                to Sarvam to extract the expense. Totals and insights are always calculated locally.
              </span>
            </li>
            <li>
              <Check size={15} />
              <span>
                This is a single-user local build. Before any public multi-user release it needs
                proper sign-in and access control.
              </span>
            </li>
            <li>
              <Check size={15} />
              <span>
                Demo data is synthetic. Your real records are never used in the demo.
              </span>
            </li>
          </ul>
        </section>

        <section className="card">
          <div className="card-head">
            <div>
              <div className="card-title">About</div>
              <div className="card-sub">Budget Buddy · Don&rsquo;t just track money. Understand it.</div>
            </div>
            <User size={18} style={{ color: 'var(--muted)' }} />
          </div>
          <div className="setting-row">
            <div>
              <h4>Version</h4>
              <p>API {health?.version || '—'} · phase 1–5 build</p>
            </div>
            <span className="badge badge-grey">build {buildStamp()}</span>
          </div>
        </section>
      </div>

      <ConfirmDialog
        open={confirmOpen}
        title="Clear all transactions?"
        message={`This permanently deletes ${count ?? 0} recorded ${count === 1 ? 'expense' : 'expenses'}. It cannot be undone.`}
        confirmLabel="Clear everything"
        danger
        busy={busy}
        onConfirm={clearAll}
        onCancel={() => setConfirmOpen(false)}
      />
    </div>
  )
}
