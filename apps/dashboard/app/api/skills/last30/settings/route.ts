import { NextResponse } from 'next/server'
import { commitAndPush, getFileContent, updateFile, withFileLock } from '@/lib/github'
import { errorResponse, syncResult } from '@/lib/http'
import { LAST30_DEFAULT_DAYS, LAST30_PERIODS } from '@/lib/last30-settings'

const path = 'skills/last30/settings.json'
const providers = ['twitterapi', 'xquik', 'twexapi', 'web']

function isIntegerInRange(value: unknown, min: number, max: number): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value >= min && value <= max
}

export async function GET() {
  try {
    const { content } = await getFileContent(path)
    const settings = JSON.parse(content)
    return NextResponse.json({ ...settings, days: settings.days ?? LAST30_DEFAULT_DAYS })
  } catch (error) {
    return errorResponse(error, 'Last30 settings could not be loaded')
  }
}

export async function PATCH(request: Request) {
  const payload = await request.json().catch(() => null)
  const { provider, maxPosts, monthlyBudgetCents, days } = payload ?? {}
  if (
    !providers.includes(provider) ||
    !isIntegerInRange(maxPosts, 1, 200) ||
    !isIntegerInRange(monthlyBudgetCents, 0, 100000) ||
    (days !== undefined && !LAST30_PERIODS.includes(days))
  ) {
    return NextResponse.json({ error: 'Invalid Last30 provider, usage limits, or research period' }, { status: 400 })
  }
  try {
    const result = await withFileLock(path, async () => {
      const { sha, content } = await getFileContent(path)
      const settings =
        JSON.stringify(
          {
            provider,
            maxPosts,
            monthlyBudgetCents,
            days: days ?? JSON.parse(content).days ?? LAST30_DEFAULT_DAYS,
          },
          null,
          2,
        ) + '\n'
      const message = 'chore: update Last30 settings'
      await updateFile(path, settings, sha, message)
      return commitAndPush([path], message)
    })
    return NextResponse.json(syncResult(result))
  } catch (error) {
    return errorResponse(error, 'Last30 settings could not be saved')
  }
}
