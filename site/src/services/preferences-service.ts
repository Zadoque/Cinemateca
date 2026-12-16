const FAVORITES_KEY = 'cinemateca-favorites'
const BROWSER_HELP_KEY = 'cinemateca-browser-help-dismissed'
export function readFavorites(): Set<string> {
  try {
    const value: unknown = JSON.parse(localStorage.getItem(FAVORITES_KEY) ?? '[]')
    return new Set(Array.isArray(value) ? value.filter((id): id is string => typeof id === 'string') : [])
  } catch { return new Set() }
}
export function saveFavorites(ids: ReadonlySet<string>) {
  try { localStorage.setItem(FAVORITES_KEY, JSON.stringify([...ids])) } catch { /* unavailable */ }
}
export function browserHelpDismissed() {
  try { return localStorage.getItem(BROWSER_HELP_KEY) === '1' } catch { return false }
}
export function dismissBrowserHelp() {
  try { localStorage.setItem(BROWSER_HELP_KEY, '1') } catch { /* unavailable */ }
}
