import { useState } from 'react'
import { labels, type Scenario } from '../types'

const preferenceKey = 'metrictrap.default-scenario'

export function useDefaultScenario() {
  const [value, setValue] = useState<Scenario>(() => {
    try {
      const saved = localStorage.getItem(preferenceKey)
      if (saved && Object.hasOwn(labels, saved)) return saved as Scenario
    } catch {
      /* Browser storage is optional. */
    }
    return 'burst'
  })
  function change(scenario: Scenario) {
    setValue(scenario)
    try {
      localStorage.setItem(preferenceKey, scenario)
    } catch {
      /* Session preference still works. */
    }
  }
  return [value, change] as const
}
