'use client'

import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import type { Skill, Run, Secret, SkillKeyRef, SkillMcpRef, McpServers } from '../lib/types'
import { modelsForHarness, pickerOptions, keyProvidedByHarness } from '../lib/constants'
import { MCP_BY_SLUG } from '../lib/mcp-catalog'
import { displayName, cronLabel, timeAgo } from '../lib/utils'
import { ScheduleEditor } from './ScheduleEditor'
import { KeyName } from './ui/KeyName'
import { McpLogo } from './ui/McpLogo'
import { Section } from './ui/Section'
import { ArrowRightLightIcon } from './glass/d/icons'
import { RunStatus, SkillRunTag, runState } from './glass/connect/run-status'
import {
  ActionButton,
  AttentionIcon,
  ATTN,
  Callout,
  CARD,
  DoneIcon,
  EmptyState,
  Field,
  FOCUS,
  LINK,
  LIST,
  PrimaryButton,
  ROW,
  Select,
  SMALL_LABEL,
  SUB,
  Switch,
  TAG,
  TAG_INK,
  TAG_MUTED,
  TITLE,
} from './glass/connect/ui'
import { cn } from '@/lib/cn'
import { LAST30_DEFAULT_DAYS, LAST30_PERIODS } from '@/lib/last30-settings'
import { useI18n } from '@/lib/i18n'

interface SkillDetailProps {
  skill: Skill
  runs: Run[]
  model: string
  harness: string
  secrets: Secret[]
  mcpServers: McpServers
  busy: Record<string, boolean>
  onToggle: (name: string, enabled: boolean) => void
  onRun: (name: string, v?: string, m?: string) => void
  onDelete: (name: string) => void
  onUpdateSchedule: (name: string, schedule: string) => void
  onUpdateVar: (name: string, v: string) => void
  onUpdateModel: (name: string, m: string) => void
  onGoToSecret: (name: string) => void
  onGoToMcp: () => void
  // Opens a run's detail. Without it the activity rows are plain (not clickable).
  onViewRun?: (run: Run) => void
}

// Status of one declared requirement (a key or an MCP server): icon + word, never color alone.
// Satisfied = smoke check; a missing required one = orange attention mark; a missing optional
// one = quiet smoke ring.
function ReqState({
  ok,
  required,
  okLabel,
  missingLabel,
}: {
  ok: boolean
  required: boolean
  okLabel: string
  missingLabel: string
}) {
  if (ok)
    return (
      <span className="inline-flex items-center gap-1.5 text-muted-foreground">
        <DoneIcon className="size-3.5" />
        {okLabel}
      </span>
    )
  if (required)
    return (
      <span className={cn('inline-flex items-center gap-1.5', ATTN)}>
        <AttentionIcon className="size-3.5" />
        {missingLabel}
      </span>
    )
  return (
    <span className="inline-flex items-center gap-1.5 text-muted-foreground">
      <span aria-hidden className="size-3 rounded-full shadow-[inset_0_0_0_1.5px_currentColor]" />
      {missingLabel}
    </span>
  )
}

// Phones: the pill drops under the text so the description keeps the full width.
const REQ_ROW = cn(ROW, 'group items-start gap-4 px-4 py-3.5 max-sm:flex-wrap max-sm:gap-y-3')
const REQ_META =
  'flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-[11.5px] font-medium tracking-[0.08em] uppercase'
// The pill on the right of a requirement row: what pressing the row does.
const REQ_GO =
  'g-chip mt-0.5 inline-flex h-9 shrink-0 items-center gap-1.5 rounded-full pr-3 pl-4 text-[13px] font-medium whitespace-nowrap transition-[background-color] duration-150 group-hover:bg-white'

// A single declared credential. The whole row jumps to Keys → Access Keys, scrolled to this
// key with its input open, so the operator can paste the value in one click.
function KeyRow({
  kref,
  secret,
  harness,
  onGoTo,
}: {
  kref: SkillKeyRef
  secret?: Secret
  harness: string
  onGoTo: (name: string) => void
}) {
  const { locale, t } = useI18n()
  const isSet = !!secret?.isSet
  // The harness may cover this key natively (Grok Build → XAI_API_KEY). Then the
  // row reads as satisfied even unset, but the key stays settable as an override
  // (it's what the Claude harness uses, and it also powers the grok gateway).
  const providedByHarness = !isSet && keyProvidedByHarness(kref.key, harness)
  const satisfied = isSet || providedByHarness
  const desc =
    secret?.description ||
    (locale === 'cs'
      ? 'Externí přihlašovací klíč používaný tímto skillem.'
      : 'Third-party credential referenced by this skill.')

  return (
    <li>
      <button
        type="button"
        onClick={() => onGoTo(kref.key)}
        title={locale === 'cs' ? 'Otevřít v Klíčích pro nastavení' : 'Open in Keys to set this key'}
        className={REQ_ROW}
      >
        <span className="min-w-0 flex-1 max-sm:basis-full">
          <span className="block font-mono text-[14px] font-medium [overflow-wrap:anywhere]">
            <KeyName name={kref.key} />
          </span>
          <span className={cn(REQ_META, 'mt-1.5')}>
            <ReqState
              ok={satisfied}
              required={!kref.optional}
              okLabel={
                isSet ? t('skillDetail.keySet') : locale === 'cs' ? 'Pokryto přes Grok Build' : 'Covered by Grok Build'
              }
              missingLabel={t('secrets.unsetBadge')}
            />
          </span>
          <span className="mt-1.5 block text-[14px] leading-[1.5] text-muted-foreground">
            {providedByHarness
              ? locale === 'cs'
                ? 'Pokryto harness nástrojem Grok Build přes vestavěné webové vyhledávání – vlastní klíč nastavte pro prémiový xAI x_search feed.'
                : 'Covered by the Grok Build harness via its built-in web search - set a key for the premium xAI x_search feed (used by both harnesses).'
              : desc}
          </span>
        </span>
        <span className={REQ_GO}>
          {isSet
            ? locale === 'cs'
              ? 'V trezoru'
              : 'In vault'
            : providedByHarness
              ? locale === 'cs'
                ? 'Přepsat'
                : 'Override'
              : t('skillDetail.configureKey')}
          <ArrowRightLightIcon className="size-3.5 transition-[translate] duration-150 group-hover:translate-x-0.5" />
        </span>
      </button>
    </li>
  )
}

// A single declared MCP server. Mirrors KeyRow: logo + name + installed state, the whole row
// jumping to the MCP page to install it.
function McpRow({ mref, installed, onGoTo }: { mref: SkillMcpRef; installed: boolean; onGoTo: () => void }) {
  const { locale } = useI18n()
  const entry = MCP_BY_SLUG[mref.slug]
  const name = entry?.name || mref.slug
  const url = entry?.url || ''
  const desc =
    entry?.description ||
    (locale === 'cs' ? 'MCP server, který tento skill volá během běhu.' : 'MCP server this skill calls during a run.')

  return (
    <li>
      <button
        type="button"
        onClick={onGoTo}
        title={locale === 'cs' ? 'Spravovat na stránce MCP' : 'Manage on the MCP page'}
        className={REQ_ROW}
      >
        <McpLogo src={entry?.logo} size={36} className="mt-0.5 size-9 rounded-[10px]" />
        <span className="min-w-0 flex-1 max-sm:basis-[calc(100%-3.25rem)]">
          <span className="block text-[15px] font-medium">{name}</span>
          <span className={cn(REQ_META, 'mt-1.5')}>
            <ReqState
              ok={installed}
              required={!mref.optional}
              okLabel={locale === 'cs' ? 'Nainstalováno' : 'Installed'}
              missingLabel={locale === 'cs' ? 'Nenainstalováno' : 'Not installed'}
            />
          </span>
          {url && <span className="mt-1.5 block truncate font-mono text-[12px] text-muted-foreground">{url}</span>}
          <span className="mt-1 block text-[14px] leading-[1.5] text-muted-foreground">{desc}</span>
        </span>
        <span className={cn(REQ_GO, 'max-sm:ml-[3.25rem]')}>
          {installed ? (locale === 'cs' ? 'Nainstalováno' : 'Installed') : locale === 'cs' ? 'Instalovat' : 'Install'}
          <ArrowRightLightIcon className="size-3.5 transition-[translate] duration-150 group-hover:translate-x-0.5" />
        </span>
      </button>
    </li>
  )
}

// Requirement group: "Required to run" / "Works better with", then the rows on one chip card.
function ReqGroup({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <p className={cn(SMALL_LABEL, 'mb-2 px-1')}>{title}</p>
      <ul className={cn(LIST, 'flex flex-col gap-0.5')}>{children}</ul>
    </div>
  )
}

export function SkillDetail({
  skill,
  runs,
  model,
  harness,
  secrets,
  mcpServers,
  busy,
  onToggle,
  onRun,
  onDelete,
  onUpdateSchedule,
  onUpdateVar,
  onUpdateModel,
  onGoToSecret,
  onGoToMcp,
  onViewRun,
}: SkillDetailProps) {
  const { locale, t, skillDescription } = useI18n()
  // Per-skill model-override options must track the active harness, like the
  // global picker (TopBar/page.tsx) - otherwise a non-claude harness only offers
  // Claude models here, so an operator can't pin a skill to e.g. kimi-k3 and
  // picking a Claude id would bake a mismatched `model:` into the skill.
  const modelOptions = modelsForHarness(harness)
  const [editingSchedule, setEditingSchedule] = useState(false)
  const [editingVar, setEditingVar] = useState(false)
  const [varDraft, setVarDraft] = useState('')

  const skillRuns = runs.filter(r => r.workflow.toLowerCase().includes(skill.name))
  // "On demand" skills carry no cron - they only fire on a manual Run now / dispatch.
  const isManual = skill.schedule === 'workflow_dispatch'

  // Join the skill's declared `requires` against the central credential registry
  // (the same list shown in Keys → Access Keys) for descriptions + set state.
  const secretByName = new Map(secrets.map(s => [s.name, s]))
  const requires = skill.requires ?? []
  const requiredKeys = requires.filter(r => !r.optional)
  const worksBetterKeys = requires.filter(r => r.optional)
  // A required key is only "missing" if it's neither set nor provided natively by
  // the active harness (Grok Build covers XAI_API_KEY via its built-in search_x).
  const missingRequired = requiredKeys.filter(
    r => !secretByName.get(r.key)?.isSet && !keyProvidedByHarness(r.key, harness),
  )

  // Join the skill's declared `mcp:` servers against the live .mcp.json config
  // (installed = its URL is present) and the MCP catalog for name/logo/url.
  const installedMcpUrls = new Set(
    Object.values(mcpServers ?? {})
      .map(s => s?.url)
      .filter((u): u is string => typeof u === 'string'),
  )
  const isMcpInstalled = (slug: string) => {
    const u = MCP_BY_SLUG[slug]?.url
    return !!u && installedMcpUrls.has(u)
  }
  const mcp = skill.mcp ?? []
  const requiredMcp = mcp.filter(m => !m.optional)
  const worksBetterMcp = mcp.filter(m => m.optional)
  const missingRequiredMcp = requiredMcp.filter(m => !isMcpInstalled(m.slug))

  const title = displayName(skill.name)
  const busyToggle = !!busy[skill.name]
  const busyRun = !!busy[`r-${skill.name}`]

  const localizedDescription = skill.description ? skillDescription(skill.name, skill.description) : ''

  return (
    <div className="space-y-[clamp(36px,4vw,56px)]">
      <header className="max-sm:text-center">
        <h1 className={TITLE}>{title}</h1>
        {localizedDescription && (
          <p className={cn('mt-4 max-w-[78ch] text-pretty max-sm:mx-auto', SUB)}>{localizedDescription}</p>
        )}

        <div className="mt-7 flex flex-wrap items-center gap-x-8 gap-y-3 max-sm:justify-center">
          <Switch
            on={skill.enabled}
            disabled={busyToggle}
            onChange={next => {
              if (!busyToggle) onToggle(skill.name, next)
            }}
            label={busyToggle ? t('common.saving') : skill.enabled ? t('common.enabled') : t('common.disabled')}
            title={
              skill.enabled
                ? locale === 'cs'
                  ? 'Zapnuto – klikněte pro vypnutí'
                  : 'Enabled - click to disable'
                : locale === 'cs'
                  ? 'Vypnuto – klikněte pro zapnutí'
                  : 'Disabled - click to enable'
            }
          />
          <SkillRunTag skill={skill} runs={runs} />
          <PrimaryButton
            onClick={() => onRun(skill.name, skill.var, skill.model)}
            disabled={busyRun}
            className="sm:ml-auto"
          >
            {busyRun ? t('skillDetail.running') : t('skillDetail.runNow')}
          </PrimaryButton>
        </div>
      </header>

      <Section
        label={t('skillDetail.scheduleLabel')}
        action={
          <ActionButton onClick={() => setEditingSchedule(!editingSchedule)} aria-expanded={editingSchedule}>
            {editingSchedule ? t('common.cancel') : locale === 'cs' ? 'Změnit rozvrh' : 'Change schedule'}
          </ActionButton>
        }
      >
        {editingSchedule ? (
          <div className={cn(CARD, 'p-4 sm:p-5')}>
            <ScheduleEditor
              cron={skill.schedule}
              onSave={c => {
                onUpdateSchedule(skill.name, c)
                setEditingSchedule(false)
              }}
            />
          </div>
        ) : (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
            <span
              className={cn(
                'font-display text-[clamp(1.75rem,3vw,2.25rem)] leading-[1.1] font-light tracking-[-0.03em]',
                !(skill.enabled && !isManual) && 'text-muted-foreground',
              )}
            >
              {cronLabel(skill.schedule)}
            </span>
            <span className={cn(TAG, !skill.enabled ? TAG_MUTED : isManual ? TAG_MUTED : TAG_INK)}>
              {!skill.enabled
                ? t('common.disabled')
                : isManual
                  ? locale === 'cs'
                    ? 'Pouze ručně'
                    : 'Manual only'
                  : locale === 'cs'
                    ? 'Běží automaticky'
                    : 'Runs automatically'}
            </span>
          </div>
        )}
      </Section>

      {requires.length > 0 && (
        <Section label={locale === 'cs' ? 'API klíče' : 'API keys'}>
          <div className="space-y-5">
            {missingRequired.length > 0 && (
              <Callout
                attention
                role="status"
                title={
                  locale === 'cs'
                    ? `Chybí ${missingRequired.length} povinný klíč`
                    : `Missing ${missingRequired.length} required key${missingRequired.length > 1 ? 's' : ''}`
                }
              >
                {locale === 'cs'
                  ? 'Tento skill nebude fungovat, dokud nenastavíte: '
                  : 'This skill won’t work until set: '}
                {missingRequired.map((r, i) => (
                  <span key={r.key}>
                    {i > 0 && ', '}
                    <button
                      type="button"
                      onClick={() => onGoToSecret(r.key)}
                      title={locale === 'cs' ? 'Otevřít v Klíčích' : 'Open in Keys to set this key'}
                      className={cn(LINK, 'font-mono text-[14px]')}
                    >
                      {r.key}
                    </button>
                  </span>
                ))}
              </Callout>
            )}
            {requiredKeys.length > 0 && (
              <ReqGroup title={locale === 'cs' ? 'Povinné pro spuštění' : 'Required to run'}>
                {requiredKeys.map(r => (
                  <KeyRow
                    key={r.key}
                    kref={r}
                    secret={secretByName.get(r.key)}
                    harness={harness}
                    onGoTo={onGoToSecret}
                  />
                ))}
              </ReqGroup>
            )}
            {worksBetterKeys.length > 0 && (
              <ReqGroup title={locale === 'cs' ? 'Funguje lépe s' : 'Works better with'}>
                {worksBetterKeys.map(r => (
                  <KeyRow
                    key={r.key}
                    kref={r}
                    secret={secretByName.get(r.key)}
                    harness={harness}
                    onGoTo={onGoToSecret}
                  />
                ))}
              </ReqGroup>
            )}
          </div>
        </Section>
      )}

      {mcp.length > 0 && (
        <Section label={t('skillDetail.mcpHeading')}>
          <div className="space-y-5">
            {missingRequiredMcp.length > 0 && (
              <Callout
                attention
                role="status"
                title={
                  locale === 'cs'
                    ? `Chybí ${missingRequiredMcp.length} povinný MCP server`
                    : `Missing ${missingRequiredMcp.length} required MCP server${missingRequiredMcp.length > 1 ? 's' : ''}`
                }
              >
                {locale === 'cs' ? (
                  <>
                    Tento skill nebude fungovat, dokud jej nenainstalujete na{' '}
                    <button type="button" onClick={onGoToMcp} className={LINK}>
                      stránce MCP
                    </button>
                    :{' '}
                  </>
                ) : (
                  <>
                    This skill won&apos;t work until {missingRequiredMcp.length > 1 ? 'they are' : 'it is'} installed
                    from the{' '}
                    <button type="button" onClick={onGoToMcp} className={LINK}>
                      MCP page
                    </button>
                    :{' '}
                  </>
                )}
                <span className="font-medium text-foreground">
                  {missingRequiredMcp.map(m => MCP_BY_SLUG[m.slug]?.name || m.slug).join(', ')}
                </span>
              </Callout>
            )}
            {requiredMcp.length > 0 && (
              <ReqGroup title={locale === 'cs' ? 'Povinné pro spuštění' : 'Required to run'}>
                {requiredMcp.map(m => (
                  <McpRow key={m.slug} mref={m} installed={isMcpInstalled(m.slug)} onGoTo={onGoToMcp} />
                ))}
              </ReqGroup>
            )}
            {worksBetterMcp.length > 0 && (
              <ReqGroup title={locale === 'cs' ? 'Funguje lépe s' : 'Works better with'}>
                {worksBetterMcp.map(m => (
                  <McpRow key={m.slug} mref={m} installed={isMcpInstalled(m.slug)} onGoTo={onGoToMcp} />
                ))}
              </ReqGroup>
            )}
          </div>
        </Section>
      )}

      <Section label={locale === 'cs' ? 'Nastavení skillu' : 'Skill settings'}>
        {skill.varHint && (
          <p className="mb-3 max-w-[78ch] text-[15px] leading-[1.55] text-muted-foreground">{skill.varHint}</p>
        )}
        {editingVar ? (
          <div className="flex flex-wrap items-end gap-2">
            <Field
              label="Setting"
              hideLabel
              type="text"
              value={varDraft}
              onChange={e => setVarDraft(e.target.value)}
              onKeyDown={e => {
                if (e.key === 'Enter') {
                  onUpdateVar(skill.name, varDraft)
                  setEditingVar(false)
                }
              }}
              placeholder="e.g. AI, bitcoin, owner/repo"
              autoFocus
              className="min-w-0 flex-1 basis-[16rem]"
            />
            <div className="flex gap-2">
              <ActionButton onClick={() => setEditingVar(false)} className="h-12 px-5">
                {t('common.cancel')}
              </ActionButton>
              <PrimaryButton
                onClick={() => {
                  onUpdateVar(skill.name, varDraft)
                  setEditingVar(false)
                }}
                className="h-12 px-5"
              >
                {t('common.save')}
              </PrimaryButton>
            </div>
          </div>
        ) : skill.var ? (
          <button
            type="button"
            onClick={() => {
              setEditingVar(true)
              setVarDraft(skill.var)
            }}
            className={cn(
              'group flex max-w-full cursor-pointer items-center gap-3 rounded-[14px] py-1 text-left',
              FOCUS,
            )}
            title="Click to edit"
          >
            <span className="min-w-0 font-display text-[clamp(1.375rem,2.4vw,1.875rem)] leading-[1.2] font-light tracking-[-0.02em] [overflow-wrap:anywhere]">
              &ldquo;{skill.var}&rdquo;
            </span>
            <span className="g-chip inline-flex h-9 shrink-0 items-center rounded-full px-4 text-[13px] font-medium opacity-100 transition-opacity duration-150 sm:opacity-0 sm:group-hover:opacity-100 sm:group-focus-visible:opacity-100">
              {t('common.edit')}
            </span>
          </button>
        ) : (
          <button
            type="button"
            onClick={() => {
              setEditingVar(true)
              setVarDraft('')
            }}
            className={cn(
              'group flex w-full cursor-pointer items-center gap-3 rounded-[22px] px-5 py-4 text-left shadow-[inset_0_0_0_1px_var(--line)] transition-[background-color] duration-150 hover:bg-[var(--hover)]',
              FOCUS,
            )}
          >
            <span className="text-[15px] text-muted-foreground">
              {locale === 'cs' ? 'Žádné vlastní nastavení' : 'No custom settings'}
            </span>
            <span className="g-chip ml-auto inline-flex h-9 shrink-0 items-center gap-1.5 rounded-full px-4 text-[13px] font-medium whitespace-nowrap">
              <svg
                aria-hidden
                viewBox="0 0 16 16"
                className="size-3.5"
                fill="none"
                stroke="currentColor"
                strokeWidth={1.6}
                strokeLinecap="round"
              >
                <path d="M8 3v10M3 8h10" />
              </svg>
              <span className="md:hidden">{locale === 'cs' ? 'Nastavit' : 'Set'}</span>
              <span className="hidden md:inline">{locale === 'cs' ? 'Nastavit var' : 'Set var'}</span>
            </span>
          </button>
        )}
        {skill.name === 'last30' && <Last30Settings />}
      </Section>

      <Section label={locale === 'cs' ? 'Úroveň modelu' : 'Capability level'}>
        <Select
          label={t('skillDetail.modelOverride')}
          hideLabel
          value={skill.model}
          onChange={e => onUpdateModel(skill.name, e.target.value)}
          className="max-w-md"
        >
          <option value="">
            {t('skillDetail.useDefault', { value: modelOptions.find(m => m.id === model)?.label ?? model })}
          </option>
          {pickerOptions(modelOptions, skill.model).map(m => (
            <option key={m.id} value={m.id}>
              {m.label}
            </option>
          ))}
        </Select>
      </Section>

      <Section
        label={locale === 'cs' ? 'Záznam aktivity' : 'Activity log'}
        action={
          skillRuns.length > 10 ? (
            <span className="font-mono text-[12px] text-muted-foreground">
              {locale === 'cs' ? `Posledních 10 z ${skillRuns.length}` : `Latest 10 of ${skillRuns.length}`}
            </span>
          ) : undefined
        }
      >
        <div className={LIST}>
          {skillRuns.length ? (
            <ul className="flex flex-col gap-0.5">
              {skillRuns.slice(0, 10).map(run => {
                const state = runState(run)
                const rowCls = cn(
                  'flex min-h-12 w-full items-center gap-3 rounded-[14px] px-3 py-2.5 text-left',
                  state === 'failed' && 'bg-[oklch(0.65_0.23_32/0.07)]',
                )
                const body = (
                  <>
                    <RunStatus run={run} className="w-[7.5rem] shrink-0" />
                    <span className="min-w-0 flex-1 truncate text-[15px]">
                      {run.conclusion === 'success'
                        ? locale === 'cs'
                          ? 'Úloha dokončena'
                          : 'Task completed'
                        : run.conclusion === 'timed_out'
                          ? locale === 'cs'
                            ? 'Vypršel čas'
                            : 'Timed out'
                          : run.conclusion === 'cancelled'
                            ? t('rightPanel.statusCancelled')
                            : run.conclusion
                              ? locale === 'cs'
                                ? 'Úloha selhala'
                                : 'Task failed'
                              : run.status === 'in_progress'
                                ? locale === 'cs'
                                  ? 'Pracuji…'
                                  : 'Working...'
                                : t('rightPanel.statusQueued')}
                    </span>
                    <time
                      dateTime={run.created_at}
                      className="shrink-0 font-mono text-[12px] text-muted-foreground tabular-nums"
                    >
                      {timeAgo(run.created_at)}
                    </time>
                  </>
                )
                return (
                  <li key={run.id}>
                    {onViewRun ? (
                      <button
                        type="button"
                        onClick={() => onViewRun(run)}
                        className={cn(
                          rowCls,
                          'cursor-pointer transition-[background-color] duration-150 hover:bg-[var(--hover)]',
                          FOCUS,
                        )}
                      >
                        {body}
                      </button>
                    ) : (
                      <div className={rowCls}>{body}</div>
                    )}
                  </li>
                )
              })}
            </ul>
          ) : (
            <EmptyState title={locale === 'cs' ? 'Žádná aktivita' : 'No activity'} />
          )}
        </div>
      </Section>

      {/* Danger zone: the one action that cannot be undone from here, kept away from Run now. */}
      <Section label={locale === 'cs' ? 'Nebezpečná zóna' : 'Danger zone'}>
        <div className="flex flex-wrap items-center gap-x-6 gap-y-3 rounded-[20px] px-5 py-4 shadow-[inset_0_0_0_1px_oklch(0.65_0.23_32/0.35)] max-sm:justify-center max-sm:text-center">
          <p className="min-w-0 flex-1 text-[15px] text-[var(--g-ink-soft)] max-sm:basis-full">
            {locale === 'cs'
              ? `Smazat ${displayName(skill.name)} z tohoto repozitáře.`
              : `Delete ${displayName(skill.name)} from this repo.`}
          </p>
          <ActionButton
            onClick={() => {
              if (
                confirm(
                  locale === 'cs' ? `Opravdu smazat ${displayName(skill.name)}?` : `Delete ${displayName(skill.name)}?`,
                )
              )
                onDelete(skill.name)
            }}
            className={ATTN}
          >
            <svg
              aria-hidden
              viewBox="0 0 16 16"
              className="size-4"
              fill="none"
              stroke="currentColor"
              strokeWidth={1.4}
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M2.75 4.25h10.5M6.25 4.25V2.75h3.5v1.5M4 4.25l.6 8.4a1 1 0 0 0 1 .93h4.8a1 1 0 0 0 1-.93l.6-8.4M6.75 7v4M9.25 7v4" />
            </svg>
            {locale === 'cs' ? 'Smazat skill' : 'Delete skill'}
          </ActionButton>
        </div>
      </Section>
    </div>
  )
}

type Last30Config = { provider: string; maxPosts: number; monthlyBudgetCents: number; days?: number }
const LAST30_SETTINGS_URL = '/api/skills/last30/settings'

function Last30Settings() {
  const [settings, setSettings] = useState<Last30Config>()
  const [saving, setSaving] = useState(false)
  const [status, setStatus] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    fetch(LAST30_SETTINGS_URL, { signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error('Settings could not be loaded.')
        setSettings(await response.json())
      })
      .catch(() => {
        if (!controller.signal.aborted) setStatus('Last30 settings could not be loaded.')
      })
    return () => controller.abort()
  }, [])

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setSaving(true)
    setStatus('')
    try {
      const response = await fetch(LAST30_SETTINGS_URL, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          provider: data.get('provider'),
          maxPosts: Number(data.get('maxPosts')),
          monthlyBudgetCents: Math.round(Number(data.get('monthlyBudget')) * 100),
          days: Number(data.get('days')),
        }),
      })
      const result = await response.json()
      if (!response.ok) throw new Error(result.error || 'Settings could not be saved.')
      setStatus(result.synced ? 'Settings saved.' : 'Saved locally. Sync to GitHub is pending.')
    } catch (error) {
      setStatus(error instanceof Error ? error.message : 'Settings could not be saved.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="mt-5">
      {settings && (
        <form onSubmit={save} className="flex flex-wrap items-end gap-3">
          <Select label="Research period" name="days" defaultValue={String(settings.days ?? LAST30_DEFAULT_DAYS)}>
            {LAST30_PERIODS.map(days => (
              <option key={days} value={days}>
                {days} days
              </option>
            ))}
          </Select>
          <Select label="X provider" name="provider" defaultValue={settings.provider}>
            <option value="twitterapi">TwitterAPI.io</option>
            <option value="xquik">Xquik</option>
            <option value="twexapi">TwexAPI</option>
            <option value="web">WebSearch</option>
          </Select>
          <Field
            label="X posts per report"
            name="maxPosts"
            type="number"
            min={1}
            max={200}
            required
            defaultValue={settings.maxPosts}
            className="w-40"
          />
          <Field
            label="Monthly X budget (USD)"
            name="monthlyBudget"
            type="number"
            min={0}
            max={1000}
            step="0.01"
            required
            defaultValue={(settings.monthlyBudgetCents / 100).toFixed(2)}
            className="w-52"
          />
          <PrimaryButton type="submit" disabled={saving} className="h-12 px-5">
            {saving ? 'Saving…' : 'Save settings'}
          </PrimaryButton>
        </form>
      )}
      <p role="status" className="mt-2 text-sm text-muted-foreground">
        {status}
      </p>
    </div>
  )
}
