import { createRoot } from 'react-dom/client'
import CatalogPage from './pages/CatalogPage.tsx'
import './styles/tailwind.css'
const root = document.getElementById('root')
if (!root) throw new Error('Elemento raiz indisponível')
createRoot(root).render(<CatalogPage />)
