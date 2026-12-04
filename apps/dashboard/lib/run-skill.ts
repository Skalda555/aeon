import { execFileSync } from 'child_process'
import { REPO_ROOT, ensureActionsCanOpenPRs } from './gh'
import { sanitizeModel } from './dispatch'
import { LAST30_DEFAULT_DAYS, LAST30_PERIODS, last30DisplayTitle } from './last30-settings'

const SKILL_NAME_RE = /^[a-z][a-z0-9-]*$/

// Dispatch a skill run via `gh workflow run aeon.yml`. Shared by
// POST /api/skills/[name]/run and `aeon skills run`. Validates the skill name,
// sanitizes var/model exactly as the route did, and — for install-skill —
// guarantees the repo's Actions-can-open-PRs setting first (the in-Actions token
// can't flip it itself). Returns the composed gh argv for dry-run/preview.
export function buildSkillRunArgs(
  name: string,
  opts: { var?: string; model?: string } = {},
  last30Days?: number,
): string[] {
  if (!SKILL_NAME_RE.test(name)) throw new Error(`Invalid skill name: ${name}`)
  const allowed = name === 'last30' ? /[^a-zA-Z0-9_ .\-/#@=]/g : /[^a-zA-Z0-9_ .\-/#@]/g
  const skillVar = typeof opts.var === 'string' ? opts.var.replace(allowed, '') : ''
  const model = sanitizeModel(opts.model)

  const args = ['workflow', 'run', 'aeon.yml', '-f', `skill=${name}`]
  if (skillVar) args.push('-f', `var=${skillVar}`)
  if (model) args.push('-f', `model=${model}`)
  if (name === 'last30') {
    const title = last30DisplayTitle(skillVar, last30Days)
    if (title) args.push('-f', `last30_title=${title}`)
  }
  return args
}

function getLast30Days(): number | undefined {
  try {
    const content = execFileSync(
      'gh',
      [
        'api',
        '-H',
        'Accept: application/vnd.github.raw+json',
        'repos/{owner}/{repo}/contents/skills/last30/settings.json',
      ],
      { stdio: 'pipe', cwd: REPO_ROOT, timeout: 5000 },
    )
    const days = JSON.parse(content.toString()).days ?? LAST30_DEFAULT_DAYS
    return LAST30_PERIODS.includes(days) ? days : undefined
  } catch {
    return undefined
  }
}

export function runSkill(name: string, opts: { var?: string; model?: string } = {}): { args: string[] } {
  const days = name === 'last30' && !last30DisplayTitle(opts.var ?? '') ? getLast30Days() : undefined
  const args = buildSkillRunArgs(name, opts, days)
  if (name === 'install-skill') ensureActionsCanOpenPRs()
  const options = { stdio: 'pipe' as const, cwd: REPO_ROOT }
  try {
    execFileSync('gh', args, options)
    return { args }
  } catch (error) {
    if (!args.at(-1)?.startsWith('last30_title=') || !/unexpected inputs/i.test(String(error))) throw error
    const legacy = args.slice(0, -2)
    execFileSync('gh', legacy, options)
    return { args: legacy }
  }
}
