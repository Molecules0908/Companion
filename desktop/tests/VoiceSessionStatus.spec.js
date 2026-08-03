import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import VoiceSessionStatus from '../src/components/VoiceSessionStatus.vue'


describe('VoiceSessionStatus', () => {
  it.each(['idle', 'recording', 'processing', 'success', 'error'])(
    'displays the %s state',
    (status) => {
      const wrapper = mount(VoiceSessionStatus, {
        props: { session: { status, text: '', error: null } },
      })

      expect(wrapper.attributes('data-voice-session-status')).toBe(status)
      expect(wrapper.text()).toContain(status)
    },
  )

  it('displays transcription and error without a draggable interaction region', () => {
    const success = mount(VoiceSessionStatus, {
      props: {
        session: { status: 'success', text: '你好 Companion', error: null },
      },
    })
    const failure = mount(VoiceSessionStatus, {
      props: {
        session: { status: 'error', text: '', error: '语音服务暂时不可用' },
      },
    })

    expect(success.get('[data-testid="voice-transcription"]').text())
      .toBe('你好 Companion')
    expect(failure.get('[data-testid="voice-error"]').text())
      .toBe('语音服务暂时不可用')
    expect(VoiceSessionStatus.__scopeId).toBeDefined()
  })

  it('displays an independent voice output error', () => {
    const wrapper = mount(VoiceSessionStatus, {
      props: {
        session: { status: 'success', text: 'reply', error: null },
        outputError: '语音输出失败',
      },
    })

    expect(wrapper.get('[data-testid="voice-output-error"]').text()).toBe(
      '语音输出失败',
    )
  })
})

