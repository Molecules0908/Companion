import { describe, expect, it, vi } from 'vitest'

import { playVoiceReply } from '../src/services/voice/voicePlayback.js'


describe('Voice reply playback lifecycle', () => {
  it('always finishes the speech lifecycle when TTS fails', async () => {
    const error = new Error('TTS unavailable')
    const calls = []
    const voiceEventAdapter = {
      onSpeechStarted: vi.fn(() => calls.push('started')),
      onSpeechFinished: vi.fn(() => calls.push('finished')),
    }
    const onError = vi.fn(() => calls.push('error'))

    const result = await playVoiceReply({
      text: 'hello',
      voiceService: { speak: vi.fn().mockRejectedValue(error) },
      voiceEventAdapter,
      onError,
    })

    expect(result).toEqual({ ok: false, error })
    expect(calls).toEqual(['started', 'finished', 'error'])
  })
})
