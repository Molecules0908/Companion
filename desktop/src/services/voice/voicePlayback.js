export async function playVoiceReply({
  text,
  voiceContext,
  voiceService,
  voiceEventAdapter,
  onError = () => {},
}) {
  voiceEventAdapter.onSpeechStarted()
  let failure = null
  try {
    const audioSource = voiceContext === undefined
      ? await voiceService.speak(text)
      : await voiceService.speak(text, voiceContext)
    return { ok: true, audioSource }
  } catch (error) {
    failure = error
  } finally {
    voiceEventAdapter.onSpeechFinished()
  }

  onError(failure)
  return { ok: false, error: failure }
}
