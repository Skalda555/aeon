export const LAST30_PERIODS = [7, 14, 30, 60, 90]
export const LAST30_DEFAULT_DAYS = 30

export function last30DisplayTitle(value: string, defaultDays?: number): string | undefined {
  const [rawTopic, ...flags] = value.trim().split(/\s+--/)
  const topic = rawTopic.replace(/\s+/g, ' ')
  if (
    !topic ||
    topic.length > 160 ||
    !/^[\p{L}\p{N}_ #$@+.,/&()'!?-]+$/u.test(topic) ||
    !/[\p{L}\p{N}]/u.test(topic) ||
    /\b(?:sk|ghp|xai|xq)[_-][\w-]{12,}|\b[A-Fa-f0-9]{32,}\b/.test(topic)
  )
    return undefined

  let days = defaultDays
  let explicitDays = false
  let quick = false
  for (const rawFlag of flags) {
    const flag = rawFlag.trim()
    if (flag === 'quick' && !quick) {
      quick = true
    } else if (/^days=[0-9]{1,3}$/.test(flag) && !explicitDays) {
      days = Number(flag.slice(5))
      explicitDays = true
    } else {
      return undefined
    }
  }
  if (days === undefined || !Number.isInteger(days) || days < 1 || days > 90) return undefined
  return `Last ${days} ${days === 1 ? 'Day' : 'Days'} – ${topic}`
}

export function last30RunLabel(workflow: string): string | undefined {
  const match = workflow.match(/^skill:\s*last30 \((.+)\)(?: \[dispatch: [^\]]+\])?$/)
  if (!match) return undefined
  const label = match[1]
  return /^Last [0-9]+ Days? – /.test(label) ? label : last30DisplayTitle(label)
}
