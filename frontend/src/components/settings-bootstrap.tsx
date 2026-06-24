import { useEffect } from 'react'
import { applyTheme, loadAssistantSettings, saveAssistantSettings } from '../lib/settings'

export function SettingsBootstrap() {
  useEffect(() => {
    const settings = loadAssistantSettings()
    saveAssistantSettings(settings)
    applyTheme(settings.theme)
  }, [])

  return null
}
