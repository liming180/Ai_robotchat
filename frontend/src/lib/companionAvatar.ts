/**
 * 伴侣头像解析：预置伴侣在后端存的是 dicebear 外链，外网抖动时会掉图。
 * 这里把常用的 8 个 seed 映射到本地打包的同一套立绘，命中就用本地文件；
 * 自定义伴侣上传的头像（http/base64）原样返回。
 */
import warm from '@/assets/avatars/warm.png'
import smart from '@/assets/avatars/smart.png'
import sweet from '@/assets/avatars/sweet.png'
import cool from '@/assets/avatars/cool.png'
import night from '@/assets/avatars/night.png'
import qi from '@/assets/avatars/qi.png'
import lan from '@/assets/avatars/lan.png'
import bai from '@/assets/avatars/bai.png'

const LOCAL: Record<string, string> = { warm, smart, sweet, cool, night, qi, lan, bai }

/** 从 dicebear 链接里抠 seed，如 ...?seed=warm&size=512 */
const seedOf = (src: string | undefined): string => {
  if (!src) return ''
  const m = /[?&]seed=([a-z0-9_-]+)/i.exec(src)
  return m ? m[1].toLowerCase() : ''
}

export const resolveCompanionAvatar = (src?: string, fallbackSeed = 'warm'): string => {
  const raw = (src || '').trim()
  if (raw && LOCAL[raw.toLowerCase()]) return LOCAL[raw.toLowerCase()]
  const seed = seedOf(raw)
  if (seed && LOCAL[seed]) return LOCAL[seed]
  if (raw) return raw
  return LOCAL[fallbackSeed] ?? LOCAL.warm
}

export const presetAvatars = ['warm', 'smart', 'sweet', 'cool', 'night'].map(s => LOCAL[s])
