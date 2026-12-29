import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from './services/api'

// Interface languages. Static labels come from the dictionary below; the
// dynamic text (insight sentences) is translated at runtime by Sarvam Mayura
// through /api/ai/translate (cached on the server).
export const LANGS = [
  { code: 'en', label: 'English' },
  { code: 'te', label: 'తెలుగు' },
]

const STORAGE_KEY = 'budgetbuddy.lang'

// English string -> Telugu. Keys are the exact English labels used in the UI.
const TE = {
  // Layout
  Dashboard: 'డాష్‌బోర్డ్',
  'Add expense': 'ఖర్చు జోడించండి',
  Records: 'రికార్డులు',
  'Money Mirror': 'మనీ మిర్రర్',
  'Weekly reflection': 'వారపు సమీక్ష',
  'What-If': 'వాట్-ఇఫ్',
  'Plan vs Reality': 'ప్లాన్ vs రియాలిటీ',
  Goals: 'లక్ష్యాలు',
  Settings: 'సెట్టింగ్‌లు',
  Menu: 'మెనూ',
  Planning: 'ప్లానింగ్',
  Insights: 'ఇన్‌సైట్స్',
  Reflection: 'సమీక్ష',
  Plan: 'ప్లాన్',
  'Understand your money': 'మీ డబ్బును అర్థం చేసుకోండి',
  Home: 'హోమ్',
  Mirror: 'మిర్రర్',
  Add: 'జోడించండి',
  Refresh: 'రిఫ్రెష్',

  // Dashboard
  'Spent this week · last 7 days': 'ఈ వారం ఖర్చు · చివరి 7 రోజులు',
  Today: 'ఈరోజు',
  'This month': 'ఈ నెల',
  'Total recorded': 'మొత్తం నమోదు',
  'Spending · last 14 days': 'ఖర్చు · చివరి 14 రోజులు',
  Daily: 'రోజువారీ',
  'Where it went': 'ఎక్కడికి వెళ్ళింది',
  'Last 14 days by category': 'చివరి 14 రోజుల్లో కేటగిరీల వారీగా',
  'What your records say': 'మీ రికార్డులు ఏమి చెబుతున్నాయి',
  'See all': 'అన్నీ చూడండి',
  'Recent expenses': 'ఇటీవలి ఖర్చులు',
  'All records': 'అన్ని రికార్డులు',
  'No expenses recorded yet': 'ఇంకా ఖర్చులు నమోదు కాలేదు',
  'Load demo data': 'డెమో డేటా లోడ్ చేయండి',
  'Add your first expense': 'మీ మొదటి ఖర్చును జోడించండి',
  'Here is where your money went, based on the expenses you have recorded.':
    'మీరు నమోదు చేసిన ఖర్చుల ఆధారంగా, మీ డబ్బు ఎక్కడికి వెళ్ళిందో ఇక్కడ ఉంది.',
  'No records last week to compare with': 'పోల్చడానికి గత వారం రికార్డులు లేవు',

  // Add expense
  'Talk-to-track': 'మాట్లాడి నమోదు చేయండి',
  'Add an expense': 'ఖర్చు జోడించండి',
  'Type or say it the way you would tell a friend. Nothing is saved until you confirm.':
    'స్నేహితుడికి చెప్పినట్టే టైప్ చేయండి లేదా చెప్పండి. మీరు నిర్ధారించే వరకు ఏదీ సేవ్ అవ్వదు.',
  'What did you spend on?': 'మీరు ఏమి ఖర్చు పెట్టారు?',
  'Several expenses in one sentence are fine.': 'ఒకే వాక్యంలో చాలా ఖర్చులు చెప్పవచ్చు.',
  'Your expenses': 'మీ ఖర్చులు',
  'Voice language': 'వాయిస్ భాష',
  Send: 'పంపండి',
  'Record voice': 'వాయిస్ రికార్డ్',
  'Add manually': 'మాన్యువల్‌గా జోడించండి',
  'Check before saving': 'సేవ్ చేసే ముందు చూడండి',
  Cancel: 'రద్దు',

  // Records
  'Your records': 'మీ రికార్డులు',
  Expenses: 'ఖర్చులు',
  'Every expense you have recorded. Correct or remove anything that looks wrong.':
    'మీరు నమోదు చేసిన ప్రతి ఖర్చు. తప్పుగా ఉన్నదాన్ని సరిచేయండి లేదా తొలగించండి.',

  // Money Mirror
  'Patterns, changes and one positive note — each one backed by the transactions behind it.':
    'నమూనాలు, మార్పులు, ఒక సానుకూల విషయం — ప్రతిదీ దాని వెనుక ఉన్న లావాదేవీలతో సహా.',
  'This week': 'ఈ వారం',
  'Last week': 'గత వారం',
  Change: 'మార్పు',
  'Repeated expense': 'పునరావృత ఖర్చు',
  'Change this week': 'ఈ వారం మార్పు',
  'Positive note': 'సానుకూల విషయం',
  'Getting started': 'మొదటి అడుగు',
  'Explain with Sarvam': 'Sarvam తో వివరించండి',
  'Show supporting records': 'సహాయక రికార్డులను చూపించు',
  'Hide supporting records': 'సహాయక రికార్డులను దాచు',

  // Weekly reflection
  'Your week, reflected': 'మీ వారం, సమీక్ష',
  'Five things to look at: what you spent most often, what changed, what repeats, one positive note and one practical opportunity.':
    'ఐదు విషయాలు: మీరు ఎక్కువసార్లు ఎందుకు ఖర్చు పెట్టారు, ఏమి మారింది, ఏమి పునరావృతమవుతోంది, ఒక సానుకూల విషయం, ఒక ఆచరణాత్మక అవకాశం.',
  'Most frequent': 'ఎక్కువసార్లు',
  'Biggest change': 'పెద్ద మార్పు',
  'Positive observation': 'సానుకూల పరిశీలన',
  'One opportunity': 'ఒక అవకాశం',
  'Listen to your reflection': 'మీ సమీక్షను వినండి',
  'Preparing audio…': 'ఆడియో సిద్ధమవుతోంది…',

  // What-If
  'What-If simulator': 'వాట్-ఇఫ్ సిమ్యులేటర్',
  'What if I changed one habit?': 'ఒక అలవాటును మార్చితే ఏమవుతుంది?',
  'A simple calculation on your own recorded numbers — clearly hypothetical, never a prediction and never a promise.':
    'మీ స్వంత రికార్డులపై ఒక సాధారణ లెక్క — ఇది ఊహాత్మకం మాత్రమే, అంచనా కాదు, హామీ కాదు.',
  'Your what-if': 'మీ వాట్-ఇఫ్',
  Category: 'కేటగిరీ',

  // Plan vs Reality
  'Your monthly plans': 'మీ నెలవారీ ప్లాన్‌లు',

  // Goals
  'Savings goals': 'పొదుపు లక్ష్యాలు',
  "What you're saving for": 'మీరు ఏమి కోసం పొదుపు చేస్తున్నారు',
  'New goal': 'కొత్త లక్ష్యం',

  // Settings
  'Your space, your rules': 'మీ స్థలం, మీ నియమాలు',
  'What Budget Buddy uses, what it stores, and how to clear it.':
    'బడ్జెట్ బడ్డీ ఏమి ఉపయోగిస్తుంది, ఏమి నిల్వ చేస్తుంది, ఎలా తొలగించాలి.',
}

const LangContext = createContext(null)

export function LangProvider({ children }) {
  const [lang, setLangState] = useState(() => {
    try {
      return window.localStorage.getItem(STORAGE_KEY) === 'te' ? 'te' : 'en'
    } catch {
      return 'en'
    }
  })

  const setLang = useCallback((code) => {
    const next = code === 'te' ? 'te' : 'en'
    setLangState(next)
    try {
      window.localStorage.setItem(STORAGE_KEY, next)
    } catch {
      // private browsing: the choice just isn't remembered
    }
  }, [])

  const t = useCallback((text) => (lang === 'te' ? TE[text] || text : text), [lang])

  const value = useMemo(() => ({ lang, setLang, t }), [lang, setLang, t])
  return <LangContext.Provider value={value}>{children}</LangContext.Provider>
}

export function useLang() {
  const ctx = useContext(LangContext)
  if (!ctx) throw new Error('useLang must be used inside LangProvider')
  return ctx
}

// --------------------------------------------------------------------------- //
// Dynamic text: translated at runtime by Sarvam Mayura (/api/ai/translate).
// A small client cache avoids asking for the same sentence twice.
// --------------------------------------------------------------------------- //

const clientCache = new Map()

export function useTranslated(texts, lang) {
  const key = texts.join('\u0000')
  const [state, setState] = useState({ key: null, values: null })

  useEffect(() => {
    if (lang !== 'te') return undefined
    let alive = true
    const missing = texts.filter((text) => text && !clientCache.has(`te|${text}`))

    const finish = () => {
      if (!alive) return
      setState({
        key,
        values: texts.map((text) => (text ? clientCache.get(`te|${text}`) || text : text)),
      })
    }

    if (missing.length === 0) {
      finish()
      return undefined
    }

    api
      .translate(missing, 'te-IN')
      .then((res) => {
        if (res.source === 'mayura') {
          missing.forEach((text, index) => clientCache.set(`te|${text}`, res.translations[index] || text))
        }
        finish()
      })
      .catch(() => finish())

    return () => {
      alive = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang, key])

  if (lang !== 'te') return texts
  if (state.key === key && state.values) return state.values
  return texts
}
