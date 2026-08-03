import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'

import App from '../src/App.vue'
import VoiceButton from '../src/components/VoiceButton.vue'
import VoiceSessionStatus from '../src/components/VoiceSessionStatus.vue'


describe('Desktop Voice Pipeline integration', () => {
  afterEach(() => {
    delete window.companion
    delete window.voice
    vi.unstubAllGlobals()
  })

  it('records, transcribes through the production bridge contract, and displays text', async () => {
    const track = { stop: vi.fn() }
    vi.stubGlobal('MediaRecorder', class {
      constructor(_stream, options = {}) {
        this.state = 'inactive'
        this.mimeType = options.mimeType ?? 'audio/webm'
        this.listeners = new Map()
      }
      static isTypeSupported(type) { return type === 'audio/webm;codecs=opus' }
      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() {
        this.state = 'inactive'
        this.listeners.get('dataavailable')?.({
          data: new Blob(['recorded voice'], { type: this.mimeType }),
        })
        this.listeners.get('stop')?.()
      }
    })
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: {
        getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      },
    })
    const transcribe = vi.fn().mockResolvedValue('完整语音链路文本')
    window.voice = { transcribe }
    window.companion = {
      sendChat: vi.fn(),
      voice: { getStatus: vi.fn().mockResolvedValue('ready') },
    }
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    expect(wrapper.getComponent(VoiceSessionStatus).props('session').status)
      .toBe('recording')

    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()

    const session = wrapper.getComponent(VoiceSessionStatus).props('session')
    expect(transcribe).toHaveBeenCalledWith(expect.any(Blob))
    expect(session).toEqual({
      status: 'success',
      text: '完整语音链路文本',
      error: null,
    })
    expect(wrapper.text()).toContain('完整语音链路文本')
    expect(window.companion.sendChat).not.toHaveBeenCalled()
    expect(track.stop).toHaveBeenCalledOnce()
  })
})

