import { afterEach, describe, expect, it, vi } from 'vitest'

import { createAvatarActionQueue } from '../src/services/avatarActionQueue.js'


describe('AvatarActionQueue', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('plays wave once and clears it after 500ms', () => {
    vi.useFakeTimers()
    const onActionChange = vi.fn()
    const queue = createAvatarActionQueue({ onActionChange })

    queue.enqueue('wave')
    expect(queue.getAction()).toBe('wave')
    vi.advanceTimersByTime(500)

    expect(queue.getAction()).toBe('none')
    expect(onActionChange).toHaveBeenNthCalledWith(1, 'wave')
    expect(onActionChange).toHaveBeenNthCalledWith(2, 'none')
  })

  it('plays queued actions in FIFO order', () => {
    vi.useFakeTimers()
    const queue = createAvatarActionQueue()

    queue.enqueue('wave')
    queue.enqueue('nod')
    vi.advanceTimersByTime(500)
    expect(queue.getAction()).toBe('nod')
    vi.advanceTimersByTime(500)
    expect(queue.getAction()).toBe('none')
  })

  it('rejects unsupported actions without replacing the current action', () => {
    const queue = createAvatarActionQueue()
    queue.enqueue('wave')

    expect(() => queue.enqueue('jump')).toThrow('Unsupported avatar action: jump')
    expect(queue.getAction()).toBe('wave')
    queue.dispose()
  })

  it('clears its timer and pending actions when disposed', () => {
    vi.useFakeTimers()
    const onActionChange = vi.fn()
    const queue = createAvatarActionQueue({ onActionChange })
    queue.enqueue('wave')
    queue.enqueue('nod')
    onActionChange.mockClear()

    queue.dispose()
    vi.advanceTimersByTime(1000)

    expect(queue.getAction()).toBe('none')
    expect(onActionChange).not.toHaveBeenCalled()
  })
})
