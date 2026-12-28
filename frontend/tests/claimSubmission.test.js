import assert from 'node:assert/strict'
import test from 'node:test'
import { submitClaim } from '../src/utils/claimSubmission.js'

test('failed attachment retries the same ticket without a second claim', async () => {
  const calls = []
  const api = { async post(url) {
    calls.push(url)
    if (calls.length === 2) throw new Error('offline')
    return { data: { ticket_id: 'TCK-123' } }
  }}
  const file = new Blob(['sample'])
  const saved = await submitClaim(api, {}, file)
  assert.ok(saved.receiptError)
  const retry = await submitClaim(api, {}, file, saved.ticketId)
  assert.deepEqual(retry, { ticketId: 'TCK-123' })
  assert.deepEqual(calls, ['/api/tickets/create', '/api/tickets/TCK-123/attachment', '/api/tickets/TCK-123/attachment'])
})

test('missing confirmation prevents attachment and does not retry creation', async () => {
  let calls = 0
  await assert.rejects(submitClaim({ post: async () => { calls++; return { data: {} } } }, {}, new Blob()), /confirmation/)
  assert.equal(calls, 1)
})
