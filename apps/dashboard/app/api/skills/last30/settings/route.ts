import { NextResponse } from 'next/server'
import { commitAndPush, getFileContent, updateFile, withFileLock } from '@/lib/github'
import { errorResponse, syncResult } from '@/lib/http'

const path = 'skills/last30/settings.json'
const providers = ['twitterapi', 'xquik', 'twexapi', 'web']

function isIntegerInRange(value: unknown, min: number, max: number): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value >= min && value <= max
}

export async function GET() {
  try {
    const { content } = await getFileContent(path)
    return NextResponse.json(JSON.parse(content))
  } catch (error) {
    return errorResponse(error, 'Last30 settings could not be loaded')
  }
}

export async function PATCH(request: Request) {
  const payload = await request.json().catch(() => null)
  const { provider, maxPosts, monthlyBudgetCents } = payload ?? {}
  if (
    !providers.includes(provider) ||
    !isIntegerInRange(maxPosts, 1, 200) ||
    !isIntegerInRange(monthlyBudgetCents, 0, 100000)
  ) {
    return NextResponse.json({ error: 'Invalid Last30 provider or usage limits' }, { status: 400 })
  }
  try {
    const result = await withFileLock(path, async () => {
      const { sha } = await getFileContent(path)
      const content = JSON.stringify({ provider, maxPosts, monthlyBudgetCents }, null, 2) + '\n'
      const message = 'chore: update Last30 provider and limits'
      await updateFile(path, content, sha, message)
      return commitAndPush([path], message)
    })
    return NextResponse.json(syncResult(result))
  } catch (error) {
    return errorResponse(error, 'Last30 settings could not be saved')
  }
}
