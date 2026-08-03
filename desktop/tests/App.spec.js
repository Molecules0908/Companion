import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { readFileSync } from 'node:fs'
import path from 'node:path'

import App from '../src/App.vue'
import ChatBubble from '../src/components/ChatBubble.vue'
import ChatHistory from '../src/components/ChatHistory.vue'
import ChatInput from '../src/components/ChatInput.vue'
import CompanionAvatar from '../src/components/CompanionAvatar.vue'
import CompanionLayout from '../src/components/CompanionLayout.vue'
import VoiceButton from '../src/components/VoiceButton.vue'
import VoiceDiagnostics from '../src/components/VoiceDiagnostics.vue'

const backendState = {
  status: 'idle',
  expression: 'neutral',
  action: 'none',
}


describe('Desktop App', () => {
  afterEach(() => {
    vi.useRealTimers()
    delete window.companion
    delete window.voice
  })

  it('keeps Voice controls offline when the preload bridge is unavailable', async () => {
    const wrapper = mount(App)
    await flushPromises()

    expect(wrapper.getComponent(VoiceButton).props('serverStatus')).toBe('offline')
  })

  it('reads, displays, and unsubscribes from Voice Server status', async () => {
    let updateStatus
    const unsubscribe = vi.fn()
    window.companion = {
      voice: {
        getStatus: vi.fn().mockResolvedValue('offline'),
        onStatusUpdate(callback) {
          updateStatus = callback
          return unsubscribe
        },
      },
    }
    const wrapper = mount(App)
    await flushPromises()

    expect(wrapper.getComponent(VoiceButton).props('serverStatus')).toBe('offline')
    updateStatus('ready')
    await wrapper.vm.$nextTick()
    expect(wrapper.getComponent(VoiceButton).props('serverStatus')).toBe('ready')

    wrapper.unmount()
    expect(unsubscribe).toHaveBeenCalledOnce()
  })

  it('does not overwrite a fresh Voice status event with a stale query', async () => {
    let updateStatus
    let resolveStatus
    window.companion = {
      voice: {
        getStatus: () => new Promise((resolve) => { resolveStatus = resolve }),
        onStatusUpdate(callback) {
          updateStatus = callback
          return vi.fn()
        },
      },
    }
    const wrapper = mount(App)

    updateStatus('offline')
    resolveStatus('starting')
    await flushPromises()

    expect(wrapper.getComponent(VoiceButton).props('serverStatus')).toBe('offline')
  })

  it('reads, displays, and unsubscribes from Voice diagnostics', async () => {
    let updateDiagnostics
    const unsubscribe = vi.fn()
    const initial = {
      status: 'ready', pid: 4321, uptime: 1000, version: '0.64',
      lastHealthCheck: null, restartCount: 1, lastError: null,
    }
    window.companion = {
      voice: {
        getDiagnostics: vi.fn().mockResolvedValue(initial),
        onDiagnosticsUpdate(callback) {
          updateDiagnostics = callback
          return unsubscribe
        },
      },
    }
    const wrapper = mount(App)
    await flushPromises()

    expect(wrapper.getComponent(VoiceDiagnostics).props('diagnostics')).toEqual(initial)
    updateDiagnostics({ ...initial, status: 'error', lastError: 'offline' })
    await wrapper.vm.$nextTick()
    expect(wrapper.getComponent(VoiceDiagnostics).text()).toContain('offline')

    wrapper.unmount()
    expect(unsubscribe).toHaveBeenCalledOnce()
  })

  it('renders the neutral AvatarState by default', () => {
    const wrapper = mount(App)

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'idle',
      expression: 'neutral',
      action: 'none',
    })
  })

  it('routes chat Avatar effects through the source adapter boundary', () => {
    const source = readFileSync(
      path.join(process.cwd(), 'src', 'App.vue'),
      'utf8',
    )

    expect(source).toContain('createAvatarEventSource')
    expect(source).toContain('createChatEventAdapter')
    expect(source).toContain('chatEventAdapter.onMessageSent()')
    expect(source).toContain('chatEventAdapter.onAssistantReply(text)')
    expect(source).not.toContain('createAvatarEffectEvent')
    expect(source).not.toMatch(/avatarEffectController\.dispatch/)
    expect(source).not.toMatch(/avatarStateMachine\.(?:enter|set|clear|restore)/)
    expect(source).not.toContain('avatarActionQueue.enqueue')
    expect(source).not.toContain('mapEmotion(')
  })

  it('wires one runtime store as a read-only Avatar snapshot source', () => {
    const source = readFileSync(
      path.join(process.cwd(), 'src', 'App.vue'),
      'utf8',
    )

    expect(source).toContain('createAvatarRuntimeStore')
    expect(source).toContain('runtimeStore.subscribe')
    expect(source).toContain(':runtime-store="runtimeStore"')
    expect(source).toContain('publishSnapshot: publishAvatarRuntimeSnapshot')
    expect(source).not.toContain('runtimeStore.update(')
  })

  it('places a Voice transcript in ChatInput without sending until submitted', async () => {
    const track = { stop: vi.fn() }
    vi.stubGlobal('MediaRecorder', class {
      constructor() {
        this.state = 'inactive'
        this.mimeType = 'audio/webm'
        this.listeners = new Map()
      }
      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() {
        this.state = 'inactive'
        this.listeners.get('dataavailable')?.({
          data: new Blob(['voice'], { type: this.mimeType }),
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
    const sendChat = vi.fn().mockResolvedValue({ ok: true })
    const transcribe = vi.fn().mockResolvedValue('voice server transcript')
    window.voice = { transcribe }
    window.companion = {
      sendChat,
      voice: {
        getStatus: vi.fn().mockResolvedValue('ready'),
        synthesize: vi.fn(),
      },
    }
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    expect(wrapper.getComponent(VoiceButton).props('state')).toBe('recording')
    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()

    expect(transcribe).toHaveBeenCalledWith(expect.any(Blob))
    expect(sendChat).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('voice server transcript')
    expect(wrapper.get('textarea').element.value).toBe('voice server transcript')
    expect(track.stop).toHaveBeenCalledOnce()

    await wrapper.get('form').trigger('submit')

    expect(sendChat).toHaveBeenCalledOnce()
    expect(sendChat).toHaveBeenCalledWith('voice server transcript')
  })

  it('speaks the assistant reply for a microphone-originated chat turn', async () => {
    let receiveMessage
    const track = { stop: vi.fn() }
    vi.stubGlobal('MediaRecorder', class {
      constructor() {
        this.state = 'inactive'
        this.mimeType = 'audio/webm'
        this.listeners = new Map()
      }
      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() {
        this.state = 'inactive'
        this.listeners.get('dataavailable')?.({
          data: new Blob(['voice'], { type: this.mimeType }),
        })
        this.listeners.get('stop')?.()
      }
    })
    vi.stubGlobal('Audio', class {
      play() {
        queueMicrotask(() => this.onended?.())
        return Promise.resolve()
      }
      pause() {}
    })
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: {
        getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      },
    })
    const synthesize = vi.fn().mockResolvedValue('data:audio/wav;base64,UklGRg==')
    window.voice = { transcribe: vi.fn().mockResolvedValue('voice transcript') }
    window.companion = {
      sendChat: vi.fn().mockResolvedValue({ ok: true }),
      showMessage(callback) {
        receiveMessage = callback
        return vi.fn()
      },
      voice: { synthesize, getStatus: vi.fn().mockResolvedValue('ready') },
    }
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    await wrapper.get('form').trigger('submit')
    const voiceContext = {
      profile: { voice_id: 'default' },
      style: { tone: 'warm' },
    }
    receiveMessage('assistant reply', voiceContext)
    await flushPromises()

    expect(synthesize).toHaveBeenCalledWith('assistant reply', voiceContext)
  })

  it('does not speak an assistant reply for a typed chat turn', async () => {
    let receiveMessage
    const synthesize = vi.fn()
    window.companion = {
      sendChat: vi.fn().mockResolvedValue({ ok: true }),
      showMessage(callback) {
        receiveMessage = callback
        return vi.fn()
      },
      voice: { synthesize },
    }
    const wrapper = mount(App)
    await wrapper.get('textarea').setValue('typed message')

    await wrapper.get('form').trigger('submit')
    receiveMessage('assistant reply')
    await flushPromises()

    expect(synthesize).not.toHaveBeenCalled()
    expect(wrapper.getComponent(ChatHistory).text()).toContain('assistant reply')
  })

  it('treats a manually replaced voice transcript as typed input', async () => {
    let receiveMessage
    const track = { stop: vi.fn() }
    vi.stubGlobal('MediaRecorder', class {
      constructor() {
        this.state = 'inactive'
        this.mimeType = 'audio/webm'
        this.listeners = new Map()
      }
      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() {
        this.state = 'inactive'
        this.listeners.get('dataavailable')?.({
          data: new Blob(['voice'], { type: this.mimeType }),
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
    const synthesize = vi.fn()
    window.voice = { transcribe: vi.fn().mockResolvedValue('voice transcript') }
    window.companion = {
      sendChat: vi.fn().mockResolvedValue({ ok: true }),
      showMessage(callback) {
        receiveMessage = callback
        return vi.fn()
      },
      voice: { synthesize, getStatus: vi.fn().mockResolvedValue('ready') },
    }
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    await wrapper.get('textarea').setValue('replacement typed message')
    await wrapper.get('form').trigger('submit')
    receiveMessage('assistant reply')
    await flushPromises()

    expect(synthesize).not.toHaveBeenCalled()
  })

  it('keeps the assistant text when microphone reply TTS fails', async () => {
    let receiveMessage
    const track = { stop: vi.fn() }
    vi.stubGlobal('MediaRecorder', class {
      constructor() {
        this.state = 'inactive'
        this.mimeType = 'audio/webm'
        this.listeners = new Map()
      }
      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() {
        this.state = 'inactive'
        this.listeners.get('dataavailable')?.({
          data: new Blob(['voice'], { type: this.mimeType }),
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
    window.voice = { transcribe: vi.fn().mockResolvedValue('voice transcript') }
    window.companion = {
      sendChat: vi.fn().mockResolvedValue({ ok: true }),
      showMessage(callback) {
        receiveMessage = callback
        return vi.fn()
      },
      voice: {
        synthesize: vi.fn().mockRejectedValue(new Error('TTS unavailable')),
        getStatus: vi.fn().mockResolvedValue('ready'),
      },
    }
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    await wrapper.get('form').trigger('submit')
    receiveMessage('assistant reply remains visible')
    await flushPromises()

    expect(wrapper.getComponent(ChatHistory).text()).toContain(
      'assistant reply remains visible',
    )
    expect(wrapper.get('[data-testid="voice-output-error"]').text()).toBe(
      '语音输出失败',
    )
  })

  it('releases the microphone stream when unmounted during recording', async () => {
    const track = { stop: vi.fn() }
    vi.stubGlobal('MediaRecorder', class {
      constructor() {
        this.state = 'inactive'
        this.mimeType = 'audio/webm'
      }
      addEventListener() {}
      start() { this.state = 'recording' }
      stop() { this.state = 'inactive' }
    })
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: {
        getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      },
    })
    window.companion = {
      voice: { getStatus: vi.fn().mockResolvedValue('ready') },
    }
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    wrapper.unmount()

    expect(track.stop).toHaveBeenCalledOnce()
  })

  it('returns to idle when MediaRecorder fails during recording', async () => {
    let emitRecorderError
    const track = { stop: vi.fn() }
    vi.stubGlobal('MediaRecorder', class {
      constructor() {
        this.state = 'inactive'
        this.mimeType = 'audio/webm'
        this.listeners = new Map()
        emitRecorderError = (error) => this.listeners.get('error')?.({ error })
      }
      addEventListener(event, callback) { this.listeners.set(event, callback) }
      start() { this.state = 'recording' }
      stop() { this.state = 'inactive' }
    })
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: {
        getUserMedia: vi.fn().mockResolvedValue({ getTracks: () => [track] }),
      },
    })
    window.companion = {
      voice: { getStatus: vi.fn().mockResolvedValue('ready') },
    }
    const wrapper = mount(App)
    await flushPromises()
    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()

    emitRecorderError(new Error('device lost'))
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(VoiceButton).props('state')).toBe('idle')
    expect(wrapper.text()).toContain('录音失败，请重试')
    expect(track.stop).toHaveBeenCalledOnce()
  })

  it('prevents a second voice action while microphone permission is pending', async () => {
    let resolvePermission
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: {
        getUserMedia: vi.fn(() => new Promise((resolve) => {
          resolvePermission = resolve
        })),
      },
    })
    vi.stubGlobal('MediaRecorder', class {
      constructor() { this.state = 'inactive' }
      addEventListener() {}
      start() { this.state = 'recording' }
      stop() { this.state = 'inactive' }
    })
    window.companion = {
      voice: { getStatus: vi.fn().mockResolvedValue('ready') },
    }
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.getComponent(VoiceButton).trigger('click')
    expect(wrapper.getComponent(VoiceButton).props('state')).toBe('processing')
    expect(wrapper.getComponent(VoiceButton).props('disabled')).toBe(true)

    resolvePermission({ getTracks: () => [{ stop: vi.fn() }] })
    await flushPromises()
    expect(wrapper.getComponent(VoiceButton).props('state')).toBe('recording')
  })

  it('does not synthesize an unrelated reply after a Voice response is missing', async () => {
    let receiveMessage
    window.companion = {
      sendChat: vi.fn().mockResolvedValue({ ok: true }),
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)

    await wrapper.getComponent(VoiceButton).trigger('click')
    await flushPromises()
    receiveMessage('later text reply')
    await flushPromises()

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState').status).toBe(
      'speaking',
    )
  })

  it('starts in companion mode and switches after window resize succeeds', async () => {
    const setWindowMode = vi.fn().mockResolvedValue(undefined)
    window.companion = { setWindowMode }
    const wrapper = mount(App)

    expect(wrapper.getComponent(CompanionLayout).props('mode')).toBe('companion')
    await wrapper.get('[data-testid="mode-toggle"]').trigger('click')

    expect(setWindowMode).toHaveBeenCalledWith('chat')
    expect(wrapper.getComponent(CompanionLayout).props('mode')).toBe('chat')
  })

  it('restores the renderer mode from the Main window snapshot', async () => {
    window.companion = {
      getWindowState: vi.fn().mockResolvedValue({ x: 20, y: 30, mode: 'chat' }),
    }
    const wrapper = mount(App)

    await Promise.resolve()
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(CompanionLayout).props('mode')).toBe('chat')
  })

  it('retains the current mode when window resizing fails', async () => {
    window.companion = {
      setWindowMode: vi.fn().mockRejectedValue(new Error('resize failed')),
    }
    const wrapper = mount(App)

    await wrapper.get('[data-testid="mode-toggle"]').trigger('click')

    expect(wrapper.getComponent(CompanionLayout).props('mode')).toBe('companion')
  })

  it('does not render the old expression debug controls', () => {
    const wrapper = mount(App)

    expect(wrapper.find('[data-testid="avatar-controls"]').exists()).toBe(false)
  })

  it('sends user input through the preload bridge', async () => {
    const sendChat = vi.fn().mockResolvedValue(undefined)
    window.companion = {
      sendChat,
    }
    const wrapper = mount(App)

    await wrapper.get('textarea').setValue('我的消息')
    await wrapper.get('form').trigger('submit')

    expect(sendChat).toHaveBeenCalledWith('我的消息')
  })

  it('keeps the chat input outside the drag region', () => {
    const wrapper = mount(App)

    expect(wrapper.getComponent(ChatInput).classes()).toContain(
      'chat-input--interactive',
    )
  })

  it('blocks duplicate sends while the first request is pending', async () => {
    let resolveRequest
    const sendChat = vi.fn().mockReturnValue(
      new Promise((resolve) => {
        resolveRequest = resolve
      }),
    )
    window.companion = { sendChat }
    const wrapper = mount(App)

    await wrapper.get('textarea').setValue('只发送一次')
    await wrapper.get('form').trigger('submit')
    expect(wrapper.get('form button').attributes()).toHaveProperty('disabled')

    await wrapper.get('form').trigger('submit')
    expect(sendChat).toHaveBeenCalledOnce()

    resolveRequest()
    await Promise.resolve()
    await wrapper.vm.$nextTick()
    expect(wrapper.get('form button').attributes()).not.toHaveProperty(
      'disabled',
    )
  })

  it('uses a local thinking state while sending and applies the backend state', async () => {
    let resolveRequest
    const sendChat = vi.fn().mockReturnValue(
      new Promise((resolve) => {
        resolveRequest = resolve
      }),
    )
    window.companion = { sendChat }
    const wrapper = mount(App)

    await wrapper.get('textarea').setValue('思考一下')
    await wrapper.get('form').trigger('submit')

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'thinking',
      expression: 'thinking',
      action: 'none',
    })

    resolveRequest({
      avatar_state: {
        status: 'idle',
        expression: 'happy',
        action: 'wave',
      },
    })
    await Promise.resolve()
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'idle',
      expression: 'happy',
      action: 'wave',
    })
  })

  it('shows messages received through the preload bridge', async () => {
    let receiveMessage
    const unsubscribe = vi.fn()
    window.companion = {
      showMessage: vi.fn((callback) => {
        receiveMessage = callback
        return unsubscribe
      }),
    }
    const wrapper = mount(App)

    receiveMessage('来自 Main 的消息')
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(ChatBubble).props('message')).toBe(
      '来自 Main 的消息',
    )

    wrapper.unmount()
    expect(unsubscribe).toHaveBeenCalledOnce()
  })

  it('enters speaking when an assistant message arrives', async () => {
    let receiveMessage
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)

    receiveMessage('hello')
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'speaking', expression: 'neutral', action: 'none',
    })
  })

  it('maps assistant text to a reply-scoped emotion', async () => {
    let receiveMessage
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)

    receiveMessage('太好了，这次成功了！')
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(CompanionAvatar).props('emotion')).toBe('happy')
    expect(wrapper.getComponent(CompanionAvatar).props('avatarState').status).toBe(
      'speaking',
    )
  })

  it('plays a Backend action without replacing speaking status', async () => {
    vi.useFakeTimers()
    let receiveMessage
    let updateAvatar
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
      onAvatarUpdate: (callback) => {
        updateAvatar = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)
    receiveMessage('我会陪你')
    updateAvatar({ status: 'idle', expression: 'neutral', action: 'nod' })
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'speaking', expression: 'concerned', action: 'nod',
    })
    vi.advanceTimersByTime(500)
    await wrapper.vm.$nextTick()
    expect(wrapper.getComponent(CompanionAvatar).props('avatarState').action).toBe(
      'none',
    )
  })

  it('enters happy when a reply bubble closes then restores Backend state', async () => {
    vi.useFakeTimers()
    let receiveMessage
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)
    receiveMessage('太好了')
    await wrapper.vm.$nextTick()

    await wrapper.get('[data-testid="close-chat-bubble"]').trigger('click')
    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'idle', expression: 'happy', action: 'none',
    })

    vi.advanceTimersByTime(800)
    await wrapper.vm.$nextTick()
    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual(
      { ...backendState, action: 'none' },
    )
  })

  it('uses message length for the auto-hide timer', async () => {
    vi.useFakeTimers()
    let receiveMessage
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)

    receiveMessage('hello')
    await wrapper.vm.$nextTick()
    vi.advanceTimersByTime(3399)
    await wrapper.vm.$nextTick()
    expect(wrapper.getComponent(ChatBubble).props('message')).toBe('hello')

    vi.advanceTimersByTime(1)
    await wrapper.vm.$nextTick()
    expect(wrapper.getComponent(ChatBubble).props('message')).toBe('')
  })

  it('clears the previous timer when a new message arrives', async () => {
    vi.useFakeTimers()
    const clearTimeout = vi.spyOn(window, 'clearTimeout')
    let receiveMessage
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    mount(App)

    receiveMessage('first')
    receiveMessage('second')

    expect(clearTimeout).toHaveBeenCalled()
  })

  it('hides immediately when the bubble is manually closed', async () => {
    vi.useFakeTimers()
    let receiveMessage
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)
    receiveMessage('read me')
    await wrapper.vm.$nextTick()

    await wrapper.get('[data-testid="close-chat-bubble"]').trigger('click')

    expect(wrapper.getComponent(ChatBubble).props('message')).toBe('')
  })

  it('clears the active bubble timer when the app unmounts', () => {
    vi.useFakeTimers()
    const clearTimeout = vi.spyOn(window, 'clearTimeout')
    let receiveMessage
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)
    receiveMessage('still visible')

    wrapper.unmount()

    expect(clearTimeout).toHaveBeenCalled()
  })

  it('applies avatar updates without changing their fields', async () => {
    let updateAvatar
    window.companion = {
      onAvatarUpdate: vi.fn((callback) => {
        updateAvatar = callback
        return vi.fn()
      }),
    }
    const wrapper = mount(App)
    const nextState = {
      status: 'idle',
      expression: 'happy',
      action: 'wave',
    }

    updateAvatar(nextState)
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual(
      nextState,
    )
  })

  it('shows a connection failure when sending rejects', async () => {
    vi.useFakeTimers()
    window.companion = {
      sendChat: vi.fn().mockRejectedValue(new Error('offline')),
    }
    const wrapper = mount(App)

    await wrapper.get('textarea').setValue('测试连接')
    await wrapper.get('form').trigger('submit')
    await Promise.resolve()
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(ChatBubble).props('message')).toBe(
      '连接失败',
    )
    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'idle',
      expression: 'concerned',
      action: 'none',
    })

    vi.advanceTimersByTime(1500)
    await wrapper.vm.$nextTick()
    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual(
      backendState,
    )
  })

  it('normalizes non-Error request rejections at the adapter boundary', async () => {
    window.companion = {
      sendChat: vi.fn().mockRejectedValue('offline'),
    }
    const wrapper = mount(App)

    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('form').trigger('submit')
    await Promise.resolve()
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(ChatBubble).props('message')).toBe('连接失败')
    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'idle', expression: 'concerned', action: 'none',
    })
  })

  it('requests a new conversation through the preload bridge', async () => {
    const resetSession = vi.fn().mockResolvedValue(undefined)
    window.companion = { resetSession }
    const wrapper = mount(App)

    await wrapper.get('[data-testid="new-conversation"]').trigger('click')

    expect(resetSession).toHaveBeenCalledOnce()
  })

  it('hides the desktop window through the preload bridge', async () => {
    const hideWindow = vi.fn().mockResolvedValue(undefined)
    window.companion = { hideWindow }
    const wrapper = mount(App)

    await wrapper.get('[data-testid="hide-window"]').trigger('click')

    expect(hideWindow).toHaveBeenCalledOnce()
  })

  it('uses a local idle override and restores the backend avatar on activity', async () => {
    vi.useFakeTimers()
    let updateAvatar
    window.companion = {
      onAvatarUpdate: vi.fn((callback) => {
        updateAvatar = callback
        return vi.fn()
      }),
    }
    const wrapper = mount(App)
    const backendState = {
      status: 'idle',
      expression: 'happy',
      action: 'wave',
    }

    updateAvatar(backendState)
    await wrapper.vm.$nextTick()
    vi.advanceTimersByTime(5 * 60 * 1000)
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'idle', expression: 'neutral', action: 'none',
    })

    window.dispatchEvent(new Event('pointerdown'))
    await wrapper.vm.$nextTick()
    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual(
      { ...backendState, action: 'none' },
    )
  })

  it('does not replace thinking with idle while a request is pending', async () => {
    vi.useFakeTimers()
    window.companion = {
      sendChat: vi.fn(() => new Promise(() => {})),
    }
    const wrapper = mount(App)

    await wrapper.get('textarea').setValue('slow request')
    await wrapper.get('form').trigger('submit')
    vi.advanceTimersByTime(5 * 60 * 1000)
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(CompanionAvatar).props('avatarState')).toEqual({
      status: 'thinking', expression: 'thinking', action: 'none',
    })
  })

  it('adds the user message before the backend request completes', async () => {
    let resolveRequest
    window.companion = {
      sendChat: vi.fn(() => new Promise((resolve) => {
        resolveRequest = resolve
      })),
    }
    const wrapper = mount(App)

    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('form').trigger('submit')

    expect(wrapper.getComponent(ChatHistory).props('messages')).toMatchObject([
      { role: 'user', content: 'hello' },
    ])
    resolveRequest()
  })

  it('adds an assistant message from the existing IPC event', async () => {
    let receiveMessage
    window.companion = {
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)

    receiveMessage('assistant reply')
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(ChatHistory).props('messages')).toMatchObject([
      { role: 'assistant', content: 'assistant reply' },
    ])
    expect(wrapper.getComponent(ChatBubble).props('message')).toBe(
      'assistant reply',
    )
  })

  it('adds an assistant reply only from the IPC event', async () => {
    let receiveMessage
    window.companion = {
      sendChat: vi.fn().mockResolvedValue({ reply: 'assistant reply' }),
      showMessage: (callback) => {
        receiveMessage = callback
        return vi.fn()
      },
    }
    const wrapper = mount(App)

    await wrapper.get('textarea').setValue('hello')
    await wrapper.get('form').trigger('submit')
    await Promise.resolve()
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(ChatHistory).props('messages')).toMatchObject([
      { role: 'user', content: 'hello' },
    ])

    receiveMessage('assistant reply')
    await wrapper.vm.$nextTick()

    expect(wrapper.getComponent(ChatHistory).props('messages')).toMatchObject([
      { role: 'user', content: 'hello' },
      { role: 'assistant', content: 'assistant reply' },
    ])
  })

  it('clears local history only after session reset succeeds', async () => {
    window.companion = {
      sendChat: vi.fn().mockResolvedValue(undefined),
      resetSession: vi.fn().mockResolvedValue(undefined),
    }
    const wrapper = mount(App)
    await wrapper.get('textarea').setValue('old conversation')
    await wrapper.get('form').trigger('submit')

    await wrapper.get('[data-testid="new-conversation"]').trigger('click')

    expect(wrapper.getComponent(ChatHistory).props('messages')).toEqual([])
  })

  it('retains local history when session reset fails', async () => {
    window.companion = {
      sendChat: vi.fn().mockResolvedValue(undefined),
      resetSession: vi.fn().mockRejectedValue(new Error('reset failed')),
    }
    const wrapper = mount(App)
    await wrapper.get('textarea').setValue('keep this')
    await wrapper.get('form').trigger('submit')

    await wrapper.get('[data-testid="new-conversation"]').trigger('click')

    expect(wrapper.getComponent(ChatHistory).props('messages')).toMatchObject([
      { role: 'user', content: 'keep this' },
    ])
  })
})
