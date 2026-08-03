import { createTTSAdapter } from './ttsAdapter.js'


export function createHttpTTSAdapter({
  voiceApi = null,
} = {}) {
  return createTTSAdapter({
    synthesize(text, voiceContext) {
      const bridge = voiceApi ?? window.companion?.voice
      if (typeof bridge?.synthesize !== 'function') {
        throw new Error('Desktop Voice TTS bridge is not configured')
      }
      return voiceContext === undefined
        ? bridge.synthesize(text)
        : bridge.synthesize(text, voiceContext)
    },
  })
}
