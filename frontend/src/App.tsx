import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import AboutPage from './pages/AboutPage'
import HomePage from './pages/HomePage'
import TripsPage from './pages/TripsPage'
import { UnitProvider } from './utils/units'

export default function App() {
  return (
    <UnitProvider>
      <BrowserRouter>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/trips" element={<TripsPage />} />
            <Route path="/about" element={<AboutPage />} />
            <Route path="*" element={<section className="card"><h2>Page not found</h2><p>Use the menu above to get back on track.</p></section>} />
          </Route>
        </Routes>
      </BrowserRouter>
    </UnitProvider>
  )
}
