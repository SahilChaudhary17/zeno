import { BrowserRouter, Route, Routes } from 'react-router'
import Home from '@/pages/home/page'
import Privacy from '@/pages/legal/sub-pages/privacy/page'
import Terms from '@/pages/legal/sub-pages/terms/page'
import Login from '@/pages/login/page'
import NotFound from '@/pages/not-found/page'
import Signup from '@/pages/signup/page'
import { RequireAuth } from '@/shared/components/require-auth'
import { RequireGuest } from '@/shared/components/require-guest'
import { AuthProvider } from '@/shared/contexts/auth-context'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<RequireAuth />}>
            <Route path="/" element={<Home />} />
          </Route>
          <Route element={<RequireGuest />}>
            <Route path="/login" element={<Login />} />
            <Route path="/signup" element={<Signup />} />
          </Route>
          <Route path="/legal/privacy" element={<Privacy />} />
          <Route path="/legal/terms" element={<Terms />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
