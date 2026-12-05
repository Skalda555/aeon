'use client'

import { useI18n } from '@/lib/i18n'
import { cn } from '@/lib/cn'
import { FOCUS } from './glass/connect/recipes'

/** Compact EN / CZ segmented pill toggle for the top nav bar. */
export function LanguageSwitcher({ className }: { className?: string }) {
  const { locale, setLocale, t } = useI18n()

  return (
    <div
      role="group"
      aria-label={t('nav.language')}
      className={cn(
        'g-bead inline-flex h-11 shrink-0 items-center gap-0.5 rounded-full p-1 text-[12px] font-medium',
        className,
      )}
    >
      <button
        type="button"
        onClick={() => setLocale('en')}
        aria-pressed={locale === 'en'}
        aria-label={t('nav.switchToEnglish')}
        title="English"
        className={cn(
          'cursor-pointer rounded-full px-2.5 py-1.5 leading-none transition-colors duration-150',
          FOCUS,
          locale === 'en'
            ? 'bg-foreground text-[var(--primary-foreground)] shadow-xs'
            : 'text-muted-foreground hover:text-foreground',
        )}
      >
        EN
      </button>
      <button
        type="button"
        onClick={() => setLocale('cs')}
        aria-pressed={locale === 'cs'}
        aria-label={t('nav.switchToCzech')}
        title="Čeština"
        className={cn(
          'cursor-pointer rounded-full px-2.5 py-1.5 leading-none transition-colors duration-150',
          FOCUS,
          locale === 'cs'
            ? 'bg-foreground text-[var(--primary-foreground)] shadow-xs'
            : 'text-muted-foreground hover:text-foreground',
        )}
      >
        CZ
      </button>
    </div>
  )
}
