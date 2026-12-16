export interface BrowserEnvironment {
  userAgent?: string
  platform?: string
  maxTouchPoints?: number
  mobile?: boolean
  brave?: boolean
}
export interface BrowserRecommendation { label: string; url: string; detail?: string }
export interface BrowserNavigator extends Navigator {
  brave?: { isBrave?: () => Promise<boolean> }
  userAgentData?: { mobile?: boolean }
}
