const DEFAULT_BASE_URL = 'http://127.0.0.1:8001'
const DEFAULT_TIMEOUT_MS = 10_000


function normalizeBaseUrl(baseUrl) {
  return baseUrl.replace(/\/+$/, '')
}

export function isPcmWav(bytes) {
  if (
    bytes.length < 44
    || bytes.subarray(0, 4).toString('ascii') !== 'RIFF'
    || bytes.subarray(8, 12).toString('ascii') !== 'WAVE'
  ) {
    return false
  }

  let offset = 12
  let hasPcmFormat = false
  let hasAudioData = false
  while (offset + 8 <= bytes.length) {
    const chunkId = bytes.subarray(offset, offset + 4).toString('ascii')
    const chunkSize = bytes.readUInt32LE(offset + 4)
    const chunkStart = offset + 8
    const chunkEnd = chunkStart + chunkSize
    if (chunkEnd > bytes.length) return false
    if (chunkId === 'fmt ' && chunkSize >= 16) {
      hasPcmFormat = bytes.readUInt16LE(chunkStart) === 1
    }
    if (chunkId === 'data' && chunkSize > 0) hasAudioData = true
    offset = chunkEnd + (chunkSize % 2)
  }
  return hasPcmFormat && hasAudioData
}


export function createVoiceServerClient({
  baseUrl = process.env.COMPANION_VOICE_SERVER_URL || DEFAULT_BASE_URL,
  fetchImpl = globalThis.fetch,
  timeoutMs = DEFAULT_TIMEOUT_MS,
} = {}) {
  const request = async (path, options) => {
    const controller = new AbortController()
    const timeout = setTimeout(() => controller.abort(), timeoutMs)
    try {
      const response = await fetchImpl(`${normalizeBaseUrl(baseUrl)}${path}`, {
        ...options,
        signal: controller.signal,
      })
      if (!response.ok) {
        throw new Error(`Voice Server request failed with status ${response.status}`)
      }
      return response
    } catch (error) {
      if (controller.signal.aborted) {
        throw new Error('Voice Server request timed out', { cause: error })
      }
      if (
        error instanceof Error
        && error.message.startsWith('Voice Server request failed with status')
      ) {
        throw error
      }
      const message = error instanceof Error ? error.message : String(error)
      throw new Error(`Voice Server network request failed: ${message}`, {
        cause: error,
      })
    } finally {
      clearTimeout(timeout)
    }
  }

  return Object.freeze({
    async checkHealth() {
      try {
        const response = await request('/health', { method: 'GET' })
        const health = await response.json()
        return health?.status === 'ok'
          && health?.service === 'voice-server'
          && health?.version === '0.64'
      } catch {
        return false
      }
    },
    async transcribe({
      bytes,
      contentType = 'audio/webm',
      filename = 'recording.webm',
    }) {
      const form = new FormData()
      form.append('audio', new Blob([bytes], { type: contentType }), filename)
      const response = await request('/asr', { method: 'POST', body: form })
      const result = await response.json()
      if (typeof result?.text !== 'string') {
        throw new Error('Voice Server returned an invalid ASR response')
      }
      return result.text
    },
    async synthesize(text, voiceContext) {
      const body = { text }
      if (voiceContext?.profile !== undefined) {
        body.voice_profile = voiceContext.profile
      }
      if (voiceContext?.style !== undefined) {
        body.voice_style = voiceContext.style
      }
      const response = await request('/tts', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(body),
      })
      const contentType = response.headers.get('content-type')?.split(';')[0]
      if (typeof contentType !== 'string' || !contentType.startsWith('audio/')) {
        throw new Error('Voice Server returned an invalid TTS response')
      }
      const bytes = Buffer.from(await response.arrayBuffer())
      if (!isPcmWav(bytes)) {
        throw new Error('Voice Server returned invalid WAV audio')
      }
      return `data:${contentType};base64,${bytes.toString('base64')}`
    },
  })
}
