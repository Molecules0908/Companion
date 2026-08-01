export function createTTSAdapter({ synthesize } = {}) {
  if (typeof synthesize !== 'function') {
    throw new Error('TTS adapter requires a synthesize function')
  }
  return Object.freeze({
    synthesize: (text) => synthesize(text),
  })
}

export function createMockTTSAdapter({
  audioSource = 'data:audio/wav;base64,UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQAAAAA=',
} = {}) {
  return createTTSAdapter({
    synthesize: async () => audioSource,
  })
}
