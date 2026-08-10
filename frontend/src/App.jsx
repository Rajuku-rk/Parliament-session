import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Navbar from './components/layout/Navbar'
import Footer from './components/layout/Footer'
import Home from './pages/Home'
import SearchResults from './pages/SearchResults'
import NetaProfile from './pages/NetaProfile'
import Compare from './pages/Compare'
import AdminMedia from './pages/AdminMedia'
import About from './pages/About'
import NotFound from './pages/NotFound'
import Privacy from './pages/legal/Privacy'
import Terms from './pages/legal/Terms'
import Disclaimer from './pages/legal/Disclaimer'
import Grievance from './pages/legal/Grievance'

export default function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen flex-col">
        <Navbar />
        <main className="flex-1">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/search" element={<SearchResults />} />
            <Route path="/neta/:id" element={<NetaProfile />} />
            <Route path="/compare" element={<Compare />} />
            <Route path="/admin/media" element={<AdminMedia />} />
            <Route path="/about" element={<About />} />
            <Route path="/privacy-policy" element={<Privacy />} />
            <Route path="/terms-of-use" element={<Terms />} />
            <Route path="/disclaimer" element={<Disclaimer />} />
            <Route path="/grievance" element={<Grievance />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </main>
        <Footer />
      </div>
    </BrowserRouter>
  )
}
