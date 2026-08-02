export const PREFERRED_AUDIO_MIME_TYPES = Object.freeze([
  'audio/webm;codecs=opus',
  'audio/webm',
])


export function createAudioCapture({
  getUserMedia = (constraints) => navigator.mediaDevices.getUserMedia(constraints),
  MediaRecorderClass = globalThis.MediaRecorder,
  onRecordingError = () => {},
} = {}) {
  let stream = null
  let permissionPromise = null
  let recorder = null
  let chunks = []
  let disposed = false
  let starting = false
  let lastRecordingError = null
  let cancelPendingStop = null

  const stopTracks = (targetStream) => {
    for (const track of targetStream.getTracks()) {
      track.stop()
    }
  }

  const releaseStream = () => {
    if (stream !== null) {
      stopTracks(stream)
      stream = null
    }
  }

  const requestPermission = async () => {
    if (stream !== null) return stream
    if (permissionPromise !== null) return permissionPromise
    permissionPromise = getUserMedia({ audio: true })
      .then((acquiredStream) => {
        if (disposed) {
          stopTracks(acquiredStream)
          throw new Error('Audio capture is disposed')
        }
        stream = acquiredStream
        return stream
      })
      .finally(() => {
        permissionPromise = null
      })
    return permissionPromise
  }

  const selectMimeType = () => {
    if (typeof MediaRecorderClass?.isTypeSupported !== 'function') {
      return null
    }
    return PREFERRED_AUDIO_MIME_TYPES.find(
      (mimeType) => MediaRecorderClass.isTypeSupported(mimeType),
    ) ?? null
  }

  return Object.freeze({
    requestPermission,
    async startRecording() {
      if (disposed) {
        throw new Error('Audio capture is disposed')
      }
      if (starting) {
        throw new Error('Audio recording is already starting')
      }
      if (recorder?.state === 'recording') {
        throw new Error('Audio recording is already active')
      }
      starting = true
      lastRecordingError = null
      try {
        const activeStream = await requestPermission()
        chunks = []
        const mimeType = selectMimeType()
        recorder = mimeType === null
          ? new MediaRecorderClass(activeStream)
          : new MediaRecorderClass(activeStream, { mimeType })
        recorder.addEventListener('dataavailable', ({ data }) => {
          if (!disposed && data.size > 0) {
            chunks.push(data)
          }
        })
        recorder.addEventListener('error', (event) => {
          const error = event.error ?? new Error('Audio recording failed')
          lastRecordingError = error
          recorder = null
          chunks = []
          releaseStream()
          if (cancelPendingStop === null) {
            try {
              onRecordingError(error)
            } catch {
              // Consumer error reporting must not break microphone cleanup.
            }
          }
        })
        recorder.start()
      } catch (error) {
        recorder = null
        chunks = []
        releaseStream()
        throw error
      } finally {
        starting = false
      }
    },
    stopRecording() {
      if (recorder?.state !== 'recording') {
        if (lastRecordingError !== null) {
          const error = lastRecordingError
          lastRecordingError = null
          return Promise.reject(error)
        }
        return Promise.reject(new Error('Audio recording is not active'))
      }
      const activeRecorder = recorder
      return new Promise((resolve, reject) => {
        let settled = false
        const finish = (callback, value) => {
          if (settled) return
          settled = true
          cancelPendingStop = null
          if (recorder === activeRecorder) recorder = null
          chunks = []
          releaseStream()
          callback(value)
        }
        cancelPendingStop = () => finish(
          reject,
          new Error('Audio capture is disposed'),
        )
        activeRecorder.addEventListener('stop', () => {
          const audio = new Blob(chunks, {
            type: activeRecorder.mimeType || 'audio/webm',
          })
          finish(resolve, audio)
        })
        activeRecorder.addEventListener('error', (event) => {
          finish(reject, event.error ?? new Error('Audio recording failed'))
        })
        try {
          activeRecorder.stop()
        } catch (error) {
          finish(reject, error)
        }
      })
    },
    isRecording() {
      return recorder?.state === 'recording'
    },
    dispose() {
      disposed = true
      const activeRecorder = recorder
      cancelPendingStop?.()
      if (activeRecorder?.state === 'recording') {
        try {
          activeRecorder.stop()
        } catch {
          // Resource cleanup below is authoritative when stop fails.
        }
      }
      recorder = null
      chunks = []
      releaseStream()
    },
  })
}
