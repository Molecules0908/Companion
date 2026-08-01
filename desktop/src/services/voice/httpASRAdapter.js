import { createASRAdapter } from './asrAdapter.js'


export function createHttpASRAdapter({
  voiceApi = null,
} = {}) {
  return createASRAdapter({
    transcribe(audio) {
      const bridge = voiceApi ?? window.companion?.voice
      if (typeof bridge?.transcribe !== 'function') {
        throw new Error('Desktop Voice ASR bridge is not configured')
      }
      return bridge.transcribe(audio)
    },
  })
}
