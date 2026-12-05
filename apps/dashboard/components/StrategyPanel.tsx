'use client'

import { useState, useEffect } from 'react'
import { STRATEGY_SCAFFOLD, ARCHETYPES } from '../lib/strategy-templates'
import { cn } from '@/lib/cn'
import {
  ActionButton,
  CARD,
  Field,
  LABEL,
  Loading,
  PageHeader,
  PanelHeader,
  PrimaryButton,
  TAG,
  TAG_ATTN,
  TAG_INK,
} from './glass/connect/ui'
import { EDITOR, HINT, INLINE_CODE, TemplateCard, TextArea } from './glass/connect/forms'
import type { StrategySources } from '../lib/types'
import { useI18n } from '@/lib/i18n'

export type { StrategySources }

interface StrategyPanelProps {
  content: string
  loading: boolean
  saving: boolean
  building: boolean
  onSave: (content: string) => void
  onBuild: (sources: StrategySources) => void
}

export function StrategyPanel({ content, loading, saving, building, onSave, onBuild }: StrategyPanelProps) {
  const { locale, t } = useI18n()
  const [draft, setDraft] = useState(content)
  const [goal, setGoal] = useState('')
  const [repo, setRepo] = useState('')
  const [links, setLinks] = useState('')
  const [showTemplates, setShowTemplates] = useState(false)

  useEffect(() => {
    setDraft(content)
  }, [content])

  const dirty = draft !== content
  const unconfigured = /^> \*\*Status:\*\* unconfigured defaults/m.test(draft)
  const blank =
    draft
      .replace(/<!--[\s\S]*?-->/g, '')
      .replace(/^#.*$/gm, '')
      .replace(/^[-*\d.]+\s*$/gm, '')
      .trim().length === 0

  const applyTemplate = (next: string) => {
    if (
      !blank &&
      !unconfigured &&
      !window.confirm(
        locale === 'cs'
          ? 'Nahradit aktuální obsah editoru touto šablonou?'
          : 'Replace the current editor content with this template?',
      )
    )
      return
    setDraft(next)
    setShowTemplates(false)
  }

  const canBuild = (goal.trim().length > 0 || repo.trim().length > 0 || links.trim().length > 0) && !building
  const build = () => {
    if (canBuild) onBuild({ goal: goal.trim(), repo: repo.trim(), links: links.trim() })
  }

  return (
    <div className="space-y-[clamp(36px,4vw,56px)] pb-4">
      <PageHeader
        title={t('strategy.title')}
        sub={
          locale === 'cs' ? (
            <>
              Jeden soubor, který čte každý skill. Importuje se do <code className={INLINE_CODE}>CLAUDE.md</code>, takže
              je v kontextu každého běhu: držte jej stručný, s hlavním cílem, několika prioritami a jasnými omezeními.
            </>
          ) : (
            <>
              One file every skill reads. It is imported into <code className={INLINE_CODE}>CLAUDE.md</code>, so it sits
              in the context of every run: keep it tight, with a north star, a few priorities and the hard limits.
            </>
          )
        }
      />

      {/* Build my strategy */}
      <section aria-labelledby="strategy-build">
        <PanelHeader
          title={<span id="strategy-build">{locale === 'cs' ? 'Vytvořit strategii' : 'Build my strategy'}</span>}
        />
        <div className={cn(CARD, 'mt-3 px-4 py-5 sm:px-7 sm:py-7')}>
          <div className="space-y-4">
            <TextArea
              label={locale === 'cs' ? 'Cíl nebo projekt' : 'Goal or project'}
              hint={
                locale === 'cs'
                  ? 'Co budujete a jak vypadá úspěch'
                  : 'What you are building and what winning looks like'
              }
              value={goal}
              onChange={e => setGoal(e.target.value)}
              rows={3}
              textareaClassName="max-sm:min-h-[9rem]"
              spellCheck={false}
              placeholder={
                locale === 'cs'
                  ? 'např. Rozvíjím open-source agentní framework. Chci aktivní přispěvatele a pověst spolehlivosti, ne jen hvězdičky.'
                  : 'e.g. Growing my open-source agent framework. I want active contributors and a reputation for reliability, not just stars.'
              }
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <Field
                label={locale === 'cs' ? 'GitHub repozitář (volitelné)' : 'GitHub repo (optional)'}
                value={repo}
                onChange={e => setRepo(e.target.value)}
                onKeyDown={e => {
                  if (e.key === 'Enter') build()
                }}
                placeholder="owner/repo"
                spellCheck={false}
              />
              <Field
                label={locale === 'cs' ? 'Odkazy, oddělené čárkou' : 'Links, comma separated'}
                value={links}
                onChange={e => setLinks(e.target.value)}
                onKeyDown={e => {
                  if (e.key === 'Enter') build()
                }}
                placeholder={locale === 'cs' ? 'vasweb.cz, odkaz na prezentaci' : 'yoursite.com, deck link'}
                spellCheck={false}
              />
            </div>
          </div>

          <div className="mt-6 flex justify-end">
            <PrimaryButton onClick={build} disabled={!canBuild}>
              {building ? (locale === 'cs' ? 'Spouštím' : 'Starting') : locale === 'cs' ? 'Vytvořit' : 'Build'}
            </PrimaryButton>
          </div>
        </div>
      </section>

      {/* Editor */}
      <section aria-labelledby="strategy-file">
        <div className="flex min-h-10 flex-wrap items-center gap-3">
          <h2 id="strategy-file" className={LABEL}>
            STRATEGY.md
          </h2>
          {unconfigured ? (
            <span className={cn(TAG, TAG_ATTN)}>{locale === 'cs' ? 'Výchozí šablona' : 'Template defaults'}</span>
          ) : (
            <span className={cn(TAG, TAG_INK)}>{locale === 'cs' ? 'Upraveno' : 'Customized'}</span>
          )}
          <ActionButton
            onClick={() => setShowTemplates(v => !v)}
            aria-expanded={showTemplates}
            aria-controls="strategy-templates"
            className="ml-auto"
          >
            {showTemplates
              ? locale === 'cs'
                ? 'Zavřít šablony'
                : 'Close templates'
              : locale === 'cs'
                ? 'Šablony'
                : 'Templates'}
          </ActionButton>
        </div>

        {/* Template picker - two per row */}
        {showTemplates && (
          <div
            id="strategy-templates"
            className="mt-3 rounded-[22px] bg-[rgb(255_255_255/0.45)] p-4 shadow-[inset_0_0_0_1px_var(--line)] sm:p-5"
          >
            <p className={cn(HINT, 'max-w-[78ch]')}>
              {locale === 'cs'
                ? 'Začněte ze základní osnovy nebo archetypu ostré strategie. Nahradí obsah editoru – upravte části v závorkách podle sebe.'
                : 'Start from a scaffold, or an archetype that shows the shape of a sharp strategy. It replaces what is in the editor: edit the bracketed bits to make it yours.'}
            </p>
            <ul className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-2">
              <li className="flex">
                <TemplateCard
                  title={locale === 'cs' ? 'Prázdná osnova' : 'Blank scaffold'}
                  blurb={locale === 'cs' ? 'Vodicí nadpisy bez obsahu' : 'Guided headings, no content'}
                  onPick={() => applyTemplate(STRATEGY_SCAFFOLD)}
                />
              </li>
              {ARCHETYPES.map(a => (
                <li key={a.key} className="flex">
                  <TemplateCard title={a.label} blurb={a.blurb} onPick={() => applyTemplate(a.content)} />
                </li>
              ))}
            </ul>
          </div>
        )}

        {loading ? (
          <Loading />
        ) : (
          <>
            <label htmlFor="strategy-editor" className="sr-only">
              STRATEGY.md
            </label>
            <textarea
              id="strategy-editor"
              value={draft}
              onChange={e => setDraft(e.target.value)}
              spellCheck={false}
              rows={24}
              placeholder={STRATEGY_SCAFFOLD}
              className={cn(EDITOR, 'mt-3')}
            />
            <div className="mt-4 flex items-center justify-end gap-2">
              {dirty && (
                <ActionButton onClick={() => setDraft(content)}>
                  {locale === 'cs' ? 'Vrátit změny' : 'Revert'}
                </ActionButton>
              )}
              <PrimaryButton onClick={() => onSave(draft)} disabled={!dirty || saving}>
                {saving ? t('common.saving') : t('common.save')}
              </PrimaryButton>
            </div>
          </>
        )}
      </section>
    </div>
  )
}
