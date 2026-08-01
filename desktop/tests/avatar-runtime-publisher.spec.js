import { describe, expect, it, vi } from 'vitest'

import { publishAvatarRuntimeSnapshot } from '../src/services/avatarRuntimePublisher.js'
import { createAvatarRuntimeSnapshot } from '../src/types/avatarRuntime.js'


describe('Avatar runtime publisher', () => {
  it('emits a private DOM signal containing a serialized snapshot copy', () => {
    const target = { dispatchEvent: vi.fn() }
    const snapshot = createAvatarRuntimeSnapshot({
      status: 'thinking',
      expression: 'thinking',
      updatedAt: '2026-07-31T12:00:00.000Z',
    })

    publishAvatarRuntimeSnapshot(snapshot, target)

    const publishedEvent = target.dispatchEvent.mock.calls[0][0]
    expect(publishedEvent.type).toBe('companion:publish-avatar-runtime')
    expect(JSON.parse(publishedEvent.detail)).toEqual(snapshot)
  })
})
