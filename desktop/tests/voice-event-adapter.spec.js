import { describe, expect, it, vi } from 'vitest'

import { createVoiceEventAdapter } from '../src/services/avatar/voiceEventAdapter.js'


describe('VoiceEventAdapter', () => {
  it('converts the complete Voice lifecycle into AvatarEffectEvents', () => {
    const eventSource = { emit: vi.fn() }
    const adapter = createVoiceEventAdapter({ eventSource })

    adapter.onVoiceInputStarted()
    adapter.onVoiceInputFinished()
    adapter.onSpeechStarted()
    adapter.onSpeechFinished()

    const events = eventSource.emit.mock.calls.map(([event]) => event)
    expect(events.map(({ type }) => type)).toEqual([
      'voice_input_started',
      'voice_input_finished',
      'speech_started',
      'speech_finished',
    ])
    expect(events.every(Object.isFrozen)).toBe(true)
  })
})
