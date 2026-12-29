import { useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import {
  BookOpen,
  FlaskConical,
  Home,
  PiggyBank,
  Plus,
  PlusCircle,
  ReceiptText,
  Settings as SettingsIcon,
  Sparkles,
  Target,
  Wallet,
} from 'lucide-react'
import { api } from '../services/api'
import { useLang } from '../i18n.jsx'
import { buildStamp } from '../utils/format'

const NAV_GROUPS = [
  {
    label: 'Menu',
    items: [
      { to: '/', label: 'Dashboard', icon: Home, end: true },
      { to: '/add', label: 'Add expense', icon: PlusCircle },
      { to: '/transactions', label: 'Records', icon: ReceiptText },
    ],
  },
  {
    label: 'Money Mirror',
    items: [
      { to: '/insights', label: 'Money Mirror', icon: Sparkles, short: 'Insights' },
      { to: '/reflection', label: 'Weekly reflection', icon: BookOpen },
      { to: '/whatif', label: 'What-If', icon: FlaskConical },
    ],
  },
  {
    label: 'Planning',
    items: [
      { to: '/plan', label: 'Plan vs Reality', icon: Target },
      { to: '/goals', label: 'Goals', icon: PiggyBank },
    ],
  },
]

const TABS = [
  { to: '/', label: 'Home', icon: Home, end: true },
  { to: '/transactions', label: 'Records', icon: ReceiptText },
  { to: '/add', label: 'Add', icon: Plus, center: true },
  { to: '/insights', label: 'Mirror', icon: Sparkles },
  { to: '/settings', label: 'Settings', icon: SettingsIcon },
]

export default function Layout() {
  const [ai, setAi] = useState(null)
  const { t } = useLang()

  useEffect(() => {
    let alive = true
    api
      .health()
      .then((h) => {
        if (alive) setAi(h.ai)
      })
      .catch(() => {})
    return () => {
      alive = false
    }
  }, [])

  const products = ai
    ? [ai.chat_model, ai.stt_model, ai.translate_model, ai.tts_model].filter(Boolean)
    : []

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">
            <Wallet size={21} />
          </span>
          <div>
            <div className="brand-name">Budget Buddy</div>
            <div className="brand-tag">{t('Understand your money')}</div>
          </div>
        </div>

        <nav className="nav" aria-label="Main">
          {NAV_GROUPS.map((group) => (
            <div className="nav-group" key={group.label}>
              <div className="nav-label">{t(group.label)}</div>
              {group.items.map(({ to, label, icon: Icon, end, short }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
                >
                  <Icon size={19} />
                  {t(short || label)}
                </NavLink>
              ))}
            </div>
          ))}
        </nav>

        <div className="nav nav-tail" aria-label="Settings">
          <NavLink
            to="/settings"
            className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
          >
            <SettingsIcon size={19} />
            {t('Settings')}
          </NavLink>
        </div>

        <div className="sidebar-foot">
          <div className="ai-pill sarvam-pill" title="Sarvam AI products in use">
            <span className={`ai-dot${ai && !ai.configured ? ' off' : ''}`} />
            <div className="sarvam-pill-text">
              <strong>Powered by Sarvam</strong>
              <span>
                {ai
                  ? ai.configured
                    ? 'Sarvam-105B · Saaras · Mayura · Bulbul'
                    : 'Offline parser · add a key'
                  : 'Checking…'}
              </span>
            </div>
          </div>
          <div className="build-stamp">v0.7.1 · build {buildStamp()}</div>
        </div>
      </aside>

      <div className="main">
        <header className="mobile-header">
          <div className="brand">
            <span className="brand-mark">
              <Wallet size={19} />
            </span>
            <div>
              <div className="brand-name">Budget Buddy</div>
              <div className="brand-tag">{t('Understand your money')}</div>
            </div>
          </div>
          <span
            className={`badge ${ai && !ai.configured ? 'badge-amber' : 'badge-mint'}`}
            title={products.join(' · ')}
          >
            {ai ? (ai.configured ? 'Powered by Sarvam' : 'Offline parser') : '…'}
          </span>
        </header>

        <Outlet />
      </div>

      <nav className="tabbar" aria-label="Main">
        {TABS.map(({ to, label, icon: Icon, end, center }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            className={({ isActive }) =>
              center ? 'tab-add' : `tab-item${isActive ? ' active' : ''}`
            }
            aria-label={t(label)}
          >
            {center ? (
              <Icon size={24} />
            ) : (
              <>
                <Icon size={20} />
                {t(label)}
              </>
            )}
          </NavLink>
        ))}
      </nav>
    </div>
  )
}
