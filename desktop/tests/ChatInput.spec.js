import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ChatInput from '../src/components/ChatInput.vue'


describe('ChatInput', () => {
  it('emits input updates and the current message on submit', async () => {
    const wrapper = mount(ChatInput, {
      props: {
        modelValue: '',
      },
    })

    await wrapper.get('textarea').setValue('你好，Companion')
    await wrapper.setProps({
      modelValue: '你好，Companion',
    })
    await wrapper.get('form').trigger('submit')

    expect(wrapper.emitted('update:modelValue')).toContainEqual([
      '你好，Companion',
    ])
    expect(wrapper.emitted('send')).toEqual([
      ['你好，Companion'],
    ])
  })

  it('sends on Enter', async () => {
    const wrapper = mount(ChatInput, {
      props: {
        modelValue: '快速发送',
      },
    })

    await wrapper.get('textarea').trigger('keydown', {
      key: 'Enter',
    })

    expect(wrapper.emitted('send')).toEqual([['快速发送']])
  })

  it('keeps Shift+Enter for a newline without sending', async () => {
    const wrapper = mount(ChatInput, {
      props: {
        modelValue: '第一行',
      },
    })

    await wrapper.get('textarea').trigger('keydown', {
      key: 'Enter',
      shiftKey: true,
    })

    expect(wrapper.emitted('send')).toBeUndefined()
  })

  it('does not send empty input', async () => {
    const wrapper = mount(ChatInput, {
      props: {
        modelValue: '   ',
      },
    })

    await wrapper.get('textarea').trigger('keydown', {
      key: 'Enter',
    })

    expect(wrapper.emitted('send')).toBeUndefined()
  })

  it('disables sending while a request is active', () => {
    const wrapper = mount(ChatInput, {
      props: {
        modelValue: '消息',
        disabled: true,
      },
    })

    expect(wrapper.get('button').attributes()).toHaveProperty('disabled')
    expect(wrapper.get('textarea').attributes()).toHaveProperty('disabled')
  })
})
