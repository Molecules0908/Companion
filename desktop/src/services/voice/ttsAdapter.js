export function createTTSAdapter({ synthesize } = {}) {
  if (typeof synthesize !== 'function') {
    throw new Error('TTS adapter requires a synthesize function')
  }
  return Object.freeze({
    synthesize: (text, voiceContext) => (
      voiceContext === undefined
        ? synthesize(text)
        : synthesize(text, voiceContext)
    ),
  })
}

export function createMockTTSAdapter({
  audioSource = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=',
} = {}) {
  return createTTSAdapter({
    synthesize: async () => audioSource,
  })
}
