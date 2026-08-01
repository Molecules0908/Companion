export function createASRAdapter({ transcribe } = {}) {
  if (typeof transcribe !== 'function') {
    throw new Error('ASR adapter requires a transcribe function')
  }
  return Object.freeze({
    transcribe: (audio) => transcribe(audio),
  })
}

export function createMockASRAdapter({
  transcript = 'mock voice input',
} = {}) {
  return createASRAdapter({
    transcribe: async () => transcript,
  })
}
