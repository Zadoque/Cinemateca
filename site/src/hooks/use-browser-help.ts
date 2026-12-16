import { useEffect, useState } from 'react'
import type { BrowserNavigator, BrowserRecommendation } from '../types/browser.ts'
import { BROWSER_HELP_ENABLED, browserRecommendation, isBraveBrowser } from '../utils/browser-recommendation.ts'
import { browserHelpDismissed, dismissBrowserHelp } from '../services/preferences-service.ts'
export function useBrowserHelp() {
  const [recommendation, setRecommendation] = useState<BrowserRecommendation | null>(null)
  useEffect(() => {
    let active = true
    if (BROWSER_HELP_ENABLED && !browserHelpDismissed()) {
      const nav = navigator as BrowserNavigator
      void isBraveBrowser(nav).then(brave => {
        if (active && !browserHelpDismissed()) setRecommendation(browserRecommendation({
          userAgent: nav.userAgent, platform: nav.platform, maxTouchPoints: nav.maxTouchPoints,
          mobile: nav.userAgentData?.mobile, brave,
        }))
      })
    }
    return () => { active = false }
  }, [])
  function dismiss() { dismissBrowserHelp(); setRecommendation(null) }
  return { recommendation, dismiss }
}
