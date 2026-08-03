const EMOTION_RULES = Object.freeze([
  Object.freeze({
    emotion: 'happy',
    keywords: Object.freeze(['太好了', '成功', '厉害', '开心', '棒']),
  }),
  Object.freeze({
    emotion: 'comfort',
    keywords: Object.freeze(['别担心', '没关系', '陪你', '不用怕']),
  }),
  Object.freeze({
    emotion: 'concerned',
    keywords: Object.freeze(['失败', '错误', '抱歉', '难过']),
  }),
  Object.freeze({
    emotion: 'excited',
    keywords: Object.freeze(['激动', '惊喜', '终于']),
  }),
])

export function mapEmotion(text) {
  const content = String(text)
  const rule = EMOTION_RULES.find(({ keywords }) => (
    keywords.some((keyword) => content.includes(keyword))
  ))

  return rule?.emotion ?? 'neutral'
}
