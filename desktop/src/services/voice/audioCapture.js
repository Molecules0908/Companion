export function createAudioCapture({
  getUserMedia = (constraints) => navigator.mediaDevices.getUserMedia(constraints),
  MediaRecorderClass = globalThis.MediaRecorder,
} = {}) {
  let stream = null
  let recorder = null
  let chunks = []
  let disposed = false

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
    if (stream === null) {
      const acquiredStream = await getUserMedia({ audio: true })
      if (disposed) {
        stopTracks(acquiredStream)
        throw new Error('Audio capture is disposed')
      }
      stream = acquiredStream
    }
    return stream
  }

  return Object.freeze({
    requestPermission,
    async startRecording() {
      if (disposed) {
        throw new Error('Audio capture is disposed')
      }
      if (recorder?.state === 'recording') {
        throw new Error('Audio recording is already active')
      }
      const activeStream = await requestPermission()
      chunks = []
      try {
        recorder = new MediaRecorderClass(activeStream)
        recorder.addEventListener('dataavailable', ({ data }) => {
          if (data.size > 0) {
            chunks.push(data)
          }
        })
        recorder.addEventListener('error', () => {
          recorder = null
          chunks = []
          releaseStream()
        })
        recorder.start()
      } catch (error) {
        recorder = null
        releaseStream()
        throw error
      }
    },
    stopRecording() {
      if (recorder?.state !== 'recording') {
        return Promise.reject(new Error('Audio recording is not active'))
      }
      const activeRecorder = recorder
      return new Promise((resolve, reject) => {
        activeRecorder.addEventListener('stop', () => {
          const audio = new Blob(chunks, {
            type: activeRecorder.mimeType || 'audio/webm',
          })
          recorder = null
          chunks = []
          releaseStream()
          resolve(audio)
        })
        activeRecorder.addEventListener('error', (event) => {
          recorder = null
          chunks = []
          releaseStream()
          reject(event.error ?? new Error('Audio recording failed'))
        })
        activeRecorder.stop()
      })
    },
    isRecording() {
      return recorder?.state === 'recording'
    },
    dispose() {
      disposed = true
      if (recorder?.state === 'recording') {
        recorder.stop()
      }
      recorder = null
      chunks = []
      releaseStream()
    },
  })
}
