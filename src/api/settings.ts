import { getApi } from './api'

export type LabelOption = {
  label_type: string
  option_name: string
}

export type AppSettings = {
  default_label_type?: string
  selling_price_list?: string
  ws_address?: string
  label_options?: LabelOption[]
  default_warehouse_group?: string
  default_warehouse?: string
}

/**
 * Simple settings service wrapper for Python backend API
 * All business logic is in settings.py
 */
export function getSettingsService() {
  const api = getApi()

  return {
    get: () => api.call('label_maker.api.settings.get_settings'),
    set: (settings: Partial<AppSettings>) => api.call('label_maker.api.settings.set_settings', { settings }),
  }
}

export type SettingsService = ReturnType<typeof getSettingsService>
