import { describe, expect, it, vi } from 'vitest'

import { createHttpASRAdapter } from '../src/services/voice/httpASRAdapter.js'
import { createHttpTTSAdapter } from '../src/services/voice/httpTTSAdapter.js'


describe('HTTP Voice adapters', () => {
  it('delegates ASR audio only through the preload voice API', async () => {
    const audio = new Blob(['voice'], { type: 'audio/webm' })
    const voiceApi = { transcribe: vi.fn().mockResolvedValue('hello') }
    const adapter = createHttpASRAdapter({ voiceApi })

    await expect(adapter.transcribe(audio)).resolves.toBe('hello')
    expect(voiceApi.transcribe).toHaveBeenCalledWith(audio)
  })

  it('delegates TTS text only through the preload voice API', async () => {
    const voiceApi = {
      synthesize: vi.fn().mockResolvedValue('data:audio/wav;base64,UklGRg=='),
    }
    const adapter = createHttpTTSAdapter({ voiceApi })

    await expect(adapter.synthesize('reply')).resolves.toContain('data:audio/wav')
    expect(voiceApi.synthesize).toHaveBeenCalledWith('reply')
  })
})
