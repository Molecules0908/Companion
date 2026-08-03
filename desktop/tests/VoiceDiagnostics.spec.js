import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import VoiceDiagnostics from '../src/components/VoiceDiagnostics.vue'


describe('VoiceDiagnostics', () => {
  it('renders only the approved compact diagnostic fields', () => {
    const wrapper = mount(VoiceDiagnostics, {
      props: {
        diagnostics: {
          status: 'error', restartCount: 3, lastError: 'health failed',
        },
      },
    })

    expect(wrapper.text()).toContain('error')
    expect(wrapper.text()).toContain('3')
    expect(wrapper.text()).toContain('health failed')
    expect(wrapper.attributes('data-voice-diagnostics-status')).toBe('error')
    expect(wrapper.classes()).toContain('voice-diagnostics--interactive')
  })

  it('omits an error row when no error exists', () => {
    const wrapper = mount(VoiceDiagnostics, {
      props: {
        diagnostics: { status: 'ready', restartCount: 0, lastError: null },
      },
    })

    expect(wrapper.find('[data-testid="voice-diagnostics-error"]').exists()).toBe(false)
  })
})
