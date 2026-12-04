import { useEffect } from "react"
import { BrowserRouter, Outlet, Route, Routes, useLocation } from "react-router-dom"

import { Footer, Header, PlayerProvider } from "@/components/site"
import About from "@/pages/About"
import Blog from "@/pages/Blog"
import Contact from "@/pages/Contact"
import Home from "@/pages/Home"
import Playlist from "@/pages/Playlist"

function ScrollToTop() {
  const { pathname } = useLocation()
  useEffect(() => {
    window.scrollTo(0, 0)
  }, [pathname])
  return null
}

// One shared shell so the header, footer and Spotify player bar persist across pages.
function Layout() {
  return (
    <PlayerProvider>
      <div className="min-h-svh bg-background text-foreground antialiased">
        <ScrollToTop />
        <Header />
        <main>
          <Outlet />
        </main>
        <Footer />
      </div>
    </PlayerProvider>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Home />} />
          <Route path="about" element={<About />} />
          <Route path="playlist" element={<Playlist />} />
          <Route path="blog" element={<Blog />} />
          <Route path="contact" element={<Contact />} />
          <Route path="*" element={<Home />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
