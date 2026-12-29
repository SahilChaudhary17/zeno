import { ThemeProvider } from 'next-themes'
import { lazy, Suspense } from 'react'
import { BrowserRouter, Route, Routes } from 'react-router'
import Calendar from '@/pages/calendar/page'
import Goals from '@/pages/goals/page'
import Health from '@/pages/health/page'
import Home from '@/pages/home/page'
import Journal from '@/pages/journal/page'
import Lifestyle from '@/pages/lifestyle/page'
import Privacy from '@/pages/legal/sub-pages/privacy/page'
import Terms from '@/pages/legal/sub-pages/terms/page'
import Login from '@/pages/login/page'
import NotFound from '@/pages/not-found/page'
import Onboarding from '@/pages/onboarding/page'
import People from '@/pages/people/page'
import Profile from '@/pages/profile/page'
import Reading from '@/pages/reading/page'
import Review from '@/pages/review/page'
import Settings from '@/pages/settings/page'
import Signup from '@/pages/signup/page'
import Wallet from '@/pages/wallet/page'
import { AppShell } from '@/shared/components/app-shell'
import { AuthStatusScreen } from '@/shared/components/auth-status-screen'
import { ConsentBanner } from '@/shared/components/consent-banner'
import { RequireAuth } from '@/shared/components/require-auth'
import { RequireGuest } from '@/shared/components/require-guest'
import { RequireOnboarded } from '@/shared/components/require-onboarded'
import { TelemetryBridge } from '@/shared/components/telemetry-bridge'
import { Toaster } from '@/shared/components/toaster'
import { TooltipProvider } from '@/shared/components/ui/tooltip'
import { AuthProvider } from '@/shared/contexts/auth-context'

// Only admins load it.
const Admin = lazy(() => import('@/pages/admin/page'))

export default function App() {
  return (
    <ThemeProvider
      attribute="class"
      defaultTheme="system"
      enableSystem
      // Its pre-paint script can't run in a client-only React app; this stops React warning about it.
      scriptProps={{ type: 'application/json' }}
    >
      <TooltipProvider>
        <BrowserRouter>
          <AuthProvider>
            <TelemetryBridge />
            <ConsentBanner />
            <Routes>
              <Route element={<RequireAuth />}>
                <Route path="/onboarding" element={<Onboarding />} />
                <Route element={<RequireOnboarded />}>
                  <Route element={<AppShell />}>
                    <Route path="/" element={<Home />} />
                    <Route path="/calendar" element={<Calendar />} />
                    <Route path="/goals" element={<Goals />} />
                    <Route path="/health" element={<Health />} />
                    <Route path="/wallet" element={<Wallet />} />
                    <Route path="/people" element={<People />} />
                    <Route path="/reading" element={<Reading />} />
                    <Route path="/journal" element={<Journal />} />
                    <Route path="/review" element={<Review />} />
                    <Route path="/lifestyle" element={<Lifestyle />} />
                    <Route path="/profile" element={<Profile />} />
                    <Route path="/settings" element={<Settings />} />
                    <Route
                      path="/admin/:tab?"
                      element={
                        <Suspense fallback={<AuthStatusScreen />}>
                          <Admin />
                        </Suspense>
                      }
                    />
                  </Route>
                </Route>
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
        <Toaster />
      </TooltipProvider>
    </ThemeProvider>
  )
}
