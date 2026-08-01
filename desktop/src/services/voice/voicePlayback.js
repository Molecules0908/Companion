export async function playVoiceReply({
  text,
  voiceService,
  voiceEventAdapter,
  onError = () => {},
}) {
  voiceEventAdapter.onSpeechStarted()
  let failure = null
  try {
    const audioSource = await voiceService.speak(text)
    return { ok: true, audioSource }
  } catch (error) {
    failure = error
  } finally {
    voiceEventAdapter.onSpeechFinished()
  }

  onError(failure)
  return { ok: false, error: failure }
}
