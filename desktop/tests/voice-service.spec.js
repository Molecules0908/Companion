import { describe, expect, it, vi } from 'vitest'

import { createVoiceService } from '../src/services/voice/voiceService.js'


describe('VoiceService', () => {
  it('delegates transcription and speech to their independent adapters', async () => {
    const calls = []
    const asrAdapter = {
      transcribe: vi.fn(async () => {
        calls.push('asr')
        return 'hello'
      }),
    }
    const ttsAdapter = {
      synthesize: vi.fn(async () => {
        calls.push('tts')
        return 'audio://hello'
      }),
    }
    const audioPlayer = {
      play: vi.fn(async () => {
        calls.push('play')
        return { completed: true }
      }),
      stop: vi.fn(),
    }
    const service = createVoiceService({ asrAdapter, ttsAdapter, audioPlayer })

    await expect(service.transcribe('audio')).resolves.toBe('hello')
    await expect(service.speak('reply')).resolves.toEqual({
      audioSource: 'audio://hello',
      completed: true,
    })
    expect(audioPlayer.play).toHaveBeenCalledWith('audio://hello')
    expect(calls).toEqual(['asr', 'tts', 'play'])
  })

  it('propagates ASR and TTS failures unchanged', async () => {
    const asrError = new Error('ASR failed')
    const ttsError = new Error('TTS failed')
    const service = createVoiceService({
      asrAdapter: { transcribe: vi.fn().mockRejectedValue(asrError) },
      ttsAdapter: { synthesize: vi.fn().mockRejectedValue(ttsError) },
      audioPlayer: { play: vi.fn(), stop: vi.fn() },
    })

    await expect(service.transcribe('audio')).rejects.toBe(asrError)
    await expect(service.speak('reply')).rejects.toBe(ttsError)
  })

  it('coordinates recording stop with ASR transcription', async () => {
    const audio = new Blob(['voice'], { type: 'audio/webm' })
    const audioCapture = {
      startRecording: vi.fn().mockResolvedValue(undefined),
      stopRecording: vi.fn().mockResolvedValue(audio),
      dispose: vi.fn(),
    }
    const asrAdapter = { transcribe: vi.fn().mockResolvedValue('hello') }
    const audioPlayer = { play: vi.fn(), stop: vi.fn() }
    const service = createVoiceService({
      asrAdapter,
      ttsAdapter: { synthesize: vi.fn() },
      audioCapture,
      audioPlayer,
    })

    await service.startListening()
    await expect(service.stopListening()).resolves.toBe('hello')

    expect(audioCapture.startRecording).toHaveBeenCalledOnce()
    expect(asrAdapter.transcribe).toHaveBeenCalledWith(audio)
  })

  it('stops playback and releases capture resources on dispose', () => {
    const audioCapture = { dispose: vi.fn() }
    const audioPlayer = { stop: vi.fn() }
    const service = createVoiceService({
      asrAdapter: { transcribe: vi.fn() },
      ttsAdapter: { synthesize: vi.fn() },
      audioCapture,
      audioPlayer,
    })

    service.dispose()

    expect(audioCapture.dispose).toHaveBeenCalledOnce()
    expect(audioPlayer.stop).toHaveBeenCalledOnce()
  })
})
