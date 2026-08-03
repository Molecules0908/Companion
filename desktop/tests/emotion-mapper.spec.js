import { describe, expect, it } from 'vitest'

import { mapEmotion } from '../src/services/emotionMapper.js'


describe('EmotionMapper', () => {
  it.each([
    ['太好了，这次成功了，真棒！', 'happy'],
    ['没关系，不用担心，我会陪你。', 'comfort'],
    ['抱歉，这次出现了错误。', 'concerned'],
    ['终于完成了，真是惊喜！', 'excited'],
    ['今天是星期五。', 'neutral'],
  ])('maps %s to %s', (text, expected) => {
    expect(mapEmotion(text)).toBe(expected)
  })
})
