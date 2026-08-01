export function createAudioPlayer({
  createAudio = (source) => new Audio(source),
} = {}) {
  let activePlayback = null

  const settle = (playback, result, error = null) => {
    if (playback.settled) {
      return
    }
    playback.settled = true
    if (activePlayback === playback) {
      activePlayback = null
    }
    if (error === null) {
      playback.resolve(result)
    } else {
      playback.reject(error)
    }
  }

  const stop = () => {
    if (activePlayback === null) {
      return
    }
    const playback = activePlayback
    try {
      playback.audio.pause()
      playback.audio.currentTime = 0
    } finally {
      settle(playback, { completed: false })
    }
  }

  return Object.freeze({
    play(source) {
      stop()
      const audio = createAudio(source)
      const completion = new Promise((resolve, reject) => {
        const playback = {
          audio, resolve, reject, settled: false,
        }
        activePlayback = playback
        audio.onended = () => settle(playback, { completed: true })
        audio.onerror = () => settle(
          playback,
          null,
          new Error('Audio playback failed'),
        )
        try {
          Promise.resolve(audio.play()).catch((error) => {
            settle(playback, null, error)
          })
        } catch (error) {
          settle(playback, null, error)
        }
      })
      return completion
    },
    stop,
    isPlaying() {
      return activePlayback !== null
    },
  })
}
