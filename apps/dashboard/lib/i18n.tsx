'use client'

import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { en, type TranslationDict } from './locales/en'
import { cs } from './locales/cs'
import { CATEGORIES_CS, PACKS_CS, SKILLS_CS } from './locales/skills-cs'

export type Locale = 'en' | 'cs'

type Section = keyof TranslationDict
type TranslationKey = {
  [S in Section]: `${S}.${Extract<keyof TranslationDict[S], string>}`
}[Section]

const DICTS: Record<Locale, typeof cs> = { en, cs }

const STORAGE_KEY = 'aeon-locale'

function interpolate(template: string, vars?: Record<string, string | number>): string {
  if (!vars) return template
  return template.replace(/\{(\w+)\}/g, (_, k: string) => (vars[k] !== undefined ? String(vars[k]) : `{${k}}`))
}

export interface I18nContextValue {
  locale: Locale
  setLocale: (next: Locale) => void
  toggleLocale: () => void
  t: (key: TranslationKey, vars?: Record<string, string | number>) => string
  skillDescription: (slug: string, fallback: string) => string
  packName: (key: string, fallback: string) => string
  packDescription: (key: string, fallback: string) => string
  categoryLabel: (category: string, fallback?: string) => string
  formatDate: (input: string | number | Date, options?: Intl.DateTimeFormatOptions) => string
}

const I18nContext = createContext<I18nContextValue | null>(null)

export function I18nProvider({ children }: { children: React.ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>('en')

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY)
      if (saved === 'cs' || saved === 'en') {
        setLocaleState(saved)
        document.documentElement.lang = saved
        return
      }
      if (typeof navigator !== 'undefined' && navigator.language.toLowerCase().startsWith('cs')) {
        setLocaleState('cs')
        document.documentElement.lang = 'cs'
      }
    } catch {
      /* localStorage unavailable */
    }
  }, [])

  const setLocale = useCallback((next: Locale) => {
    setLocaleState(next)
    try {
      window.localStorage.setItem(STORAGE_KEY, next)
    } catch {
      /* ignore */
    }
    if (typeof document !== 'undefined') {
      document.documentElement.lang = next
    }
  }, [])

  const toggleLocale = useCallback(() => {
    setLocale(locale === 'en' ? 'cs' : 'en')
  }, [locale, setLocale])

  const t = useCallback(
    (key: TranslationKey, vars?: Record<string, string | number>): string => {
      const [section, item] = key.split('.') as [Section, string]
      const dict = DICTS[locale] as Record<string, Record<string, string>>
      const fallbackDict = en as Record<string, Record<string, string>>
      const raw = dict[section]?.[item] ?? fallbackDict[section]?.[item] ?? key
      return interpolate(raw, vars)
    },
    [locale],
  )

  const skillDescription = useCallback(
    (slug: string, fallback: string): string => {
      if (locale === 'cs' && SKILLS_CS[slug]) return SKILLS_CS[slug]
      return fallback
    },
    [locale],
  )

  const packName = useCallback(
    (key: string, fallback: string): string => {
      if (locale === 'cs' && PACKS_CS[key]?.name) return PACKS_CS[key].name
      return fallback
    },
    [locale],
  )

  const packDescription = useCallback(
    (key: string, fallback: string): string => {
      if (locale === 'cs' && PACKS_CS[key]?.description) return PACKS_CS[key].description
      return fallback
    },
    [locale],
  )

  const categoryLabel = useCallback(
    (category: string, fallback?: string): string => {
      if (locale === 'cs' && CATEGORIES_CS[category]) return CATEGORIES_CS[category]
      return fallback ?? category
    },
    [locale],
  )

  const formatDate = useCallback(
    (input: string | number | Date, options?: Intl.DateTimeFormatOptions): string => {
      const date = input instanceof Date ? input : new Date(input)
      if (Number.isNaN(date.getTime())) return String(input)
      return new Intl.DateTimeFormat(locale === 'cs' ? 'cs-CZ' : 'en-US', options).format(date)
    },
    [locale],
  )

  return (
    <I18nContext.Provider
      value={{
        locale,
        setLocale,
        toggleLocale,
        t,
        skillDescription,
        packName,
        packDescription,
        categoryLabel,
        formatDate,
      }}
    >
      {children}
    </I18nContext.Provider>
  )
}

const DEFAULT_I18N: I18nContextValue = {
  locale: 'en',
  setLocale: () => {},
  toggleLocale: () => {},
  t: (key, vars) => {
    const [section, item] = key.split('.') as [Section, string]
    const fallbackDict = en as Record<string, Record<string, string>>
    return interpolate(fallbackDict[section]?.[item] ?? key, vars)
  },
  skillDescription: (_slug, fallback) => fallback,
  packName: (_key, fallback) => fallback,
  packDescription: (_key, fallback) => fallback,
  categoryLabel: (category, fallback) => fallback ?? category,
  formatDate: (input, options) => {
    const date = input instanceof Date ? input : new Date(input)
    if (Number.isNaN(date.getTime())) return String(input)
    return new Intl.DateTimeFormat('en-US', options).format(date)
  },
}

export function useI18n(): I18nContextValue {
  return useContext(I18nContext) ?? DEFAULT_I18N
}
