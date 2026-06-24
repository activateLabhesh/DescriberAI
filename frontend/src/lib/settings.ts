export type AssistantProvider = 'gemini' | 'openai'
export type AssistantTheme = 'light' | 'dark' | 'system'

export type AssistantSettings = {
  provider: AssistantProvider
  temperature: number
  retrievedChunks: number
  theme: AssistantTheme
  replaceBehavior: 'soft'
  streamingTransport: 'chunked-plain'
}

const SETTINGS_STORAGE_KEY = 'describerai.stage1.settings'

export const defaultAssistantSettings: AssistantSettings = {
  provider: 'gemini',
  temperature: 0.1,
  retrievedChunks: 5,
  theme: 'system',
  replaceBehavior: 'soft',
  streamingTransport: 'chunked-plain',
}

export function loadAssistantSettings(): AssistantSettings {
  if (typeof window === 'undefined') {
    return defaultAssistantSettings
  }

  const raw = window.localStorage.getItem(SETTINGS_STORAGE_KEY)
  if (!raw) {
    return defaultAssistantSettings
  }

  try {
    return sanitizeAssistantSettings(JSON.parse(raw))
  } catch {
    return defaultAssistantSettings
  }
}

export function saveAssistantSettings(settings: AssistantSettings): void {
  if (typeof window === 'undefined') {
    return
  }

  window.localStorage.setItem(SETTINGS_STORAGE_KEY, JSON.stringify(settings))
}

export function applyTheme(theme: AssistantTheme): void {
  if (typeof document === 'undefined') {
    return
  }

  const resolvedTheme = theme === 'system'
    ? window.matchMedia('(prefers-color-scheme: dark)').matches
      ? 'dark'
      : 'light'
    : theme

  document.documentElement.dataset.theme = resolvedTheme
  document.documentElement.classList.toggle('dark', resolvedTheme === 'dark')
}

function sanitizeAssistantSettings(value: unknown): AssistantSettings {
  if (!value || typeof value !== 'object') {
    return defaultAssistantSettings
  }

  const candidate = value as Partial<AssistantSettings>

  return {
    provider: candidate.provider === 'openai' ? 'openai' : 'gemini',
    temperature: typeof candidate.temperature === 'number' ? clamp(candidate.temperature, 0, 2) : defaultAssistantSettings.temperature,
    retrievedChunks: typeof candidate.retrievedChunks === 'number' ? clamp(Math.round(candidate.retrievedChunks), 1, 10) : defaultAssistantSettings.retrievedChunks,
    theme: candidate.theme === 'light' || candidate.theme === 'dark' ? candidate.theme : 'system',
    replaceBehavior: 'soft',
    streamingTransport: 'chunked-plain',
  }
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}
