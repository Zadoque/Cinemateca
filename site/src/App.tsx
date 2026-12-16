import CatalogPage from './pages/CatalogPage.tsx'
import SharedListPage from './pages/SharedListPage.tsx'
import IntroAnimation from './components/layout/IntroAnimation.tsx'
import { useLocationHash } from './hooks/use-location-hash.ts'
import { tokenFromHash } from './utils/shared-list.ts'

export default function App() {
  const hash = useLocationHash()
  const token = tokenFromHash(hash)
  return <>{token !== null ? <SharedListPage key={token} token={token} /> : <CatalogPage />}<IntroAnimation /></>
}
