export function createVoiceService({
  asrAdapter,
  ttsAdapter,
  audioCapture = null,
  audioPlayer,
}) {
  return Object.freeze({
    transcribe(audio) {
      return asrAdapter.transcribe(audio)
    },
    startListening() {
      if (audioCapture === null) {
        return Promise.reject(new Error('Audio capture is not configured'))
      }
      return audioCapture.startRecording()
    },
    async stopListening() {
      if (audioCapture === null) {
        throw new Error('Audio capture is not configured')
      }
      const audio = await audioCapture.stopRecording()
      return asrAdapter.transcribe(audio)
    },
    async speak(text, voiceContext) {
      const audioSource = voiceContext === undefined
        ? await ttsAdapter.synthesize(text)
        : await ttsAdapter.synthesize(text, voiceContext)
      const playback = await audioPlayer.play(audioSource)
      return {
        audioSource,
        completed: playback?.completed ?? true,
      }
    },
    dispose() {
      audioPlayer.stop()
      audioCapture?.dispose()
    },
  })
}
