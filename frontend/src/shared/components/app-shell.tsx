import {
  BookOpen,
  CalendarDays,
  ClipboardCheck,
  Ellipsis,
  HeartPulse,
  History,
  House,
  Menu,
  Moon,
  Mountain,
  NotebookPen,
  Plus,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  UserRound,
  Users,
  Wallet,
  type LucideIcon,
} from 'lucide-react'
import { useTheme } from 'next-themes'
import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router'
import {
  ActivityDrawer,
  CommandPaletteDialog,
  QuickAddDialog,
} from '@/shared/components/shell-dialogs'
import { CompanionDock } from '@/shared/components/companion-dock'
import { FocusAlarm } from '@/shared/components/focus-alarm'
import { NotificationBell } from '@/shared/components/notification-bell'
import { OwnAccountButton } from '@/shared/components/own-account-button'
import { Button } from '@/shared/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from '@/shared/components/ui/dropdown-menu'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/shared/components/ui/tooltip'
import { DayProvider } from '@/shared/contexts/day-context'
import { NotificationsProvider } from '@/shared/contexts/notifications-context'
import { useAuth } from '@/shared/hooks/use-auth'
import { useDay } from '@/shared/hooks/use-day'
import { useNow } from '@/shared/hooks/use-now'
import { useWindowHeight } from '@/shared/hooks/use-window-height'
import { errorMessage } from '@/shared/lib/error-message'
import { todayIn } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'

const NAV: { to: string; label: string; icon: LucideIcon }[] = [
  { to: '/', label: strings.nav.home, icon: House },
  { to: '/calendar', label: strings.nav.calendar, icon: CalendarDays },
  { to: '/goals', label: strings.nav.goals, icon: Mountain },
  { to: '/health', label: strings.nav.health, icon: HeartPulse },
  { to: '/wallet', label: strings.nav.wallet, icon: Wallet },
  { to: '/people', label: strings.nav.people, icon: Users },
  { to: '/reading', label: strings.nav.reading, icon: BookOpen },
  { to: '/journal', label: strings.nav.journal, icon: NotebookPen },
  { to: '/review', label: strings.nav.review, icon: ClipboardCheck },
  { to: '/lifestyle', label: strings.nav.lifestyle, icon: Sparkles },
  { to: '/settings', label: strings.nav.settings, icon: Settings },
]
const ADMIN_LINK = { to: '/admin', label: strings.admin.title, icon: ShieldCheck }

/** The sidebar's pages: admins get theirs before Settings. */
function useNav() {
  const { user } = useAuth()
  return user?.role === 'admin' ? [...NAV.slice(0, -1), ADMIN_LINK, ...NAV.slice(-1)] : NAV
}
const TABS = 4 // the rest go under "More" on small screens
const SIDEBAR_FIXED = 304
const SIDEBAR_SLOT = 40
const SIDE_LINK =
  'flex size-9 shrink-0 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground'

function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme()
  const dark = resolvedTheme === 'dark'
  return (
    <Button
      variant="ghost"
      size="icon"
      aria-label={strings.nav.theme}
      onClick={() => setTheme(dark ? 'light' : 'dark')}
    >
      {dark ? <Sun /> : <Moon />}
    </Button>
  )
}

/** The account button, ringed by today's score. */
function AccountMenu() {
  const { user, logout, logoutAll } = useAuth()
  const { day } = useDay()
  const [error, setError] = useState<string | null>(null)
  const score = day?.score ?? null
  const radius = 17
  const circumference = 2 * Math.PI * radius
  const dash = score === null ? 0 : (Math.min(Math.max(score, 0), 100) / 100) * circumference
  const label = score === null ? strings.nav.dayScore : `${strings.nav.dayScore}: ${score}/100`

  function run(action: () => Promise<void>) {
    setError(null)
    action().catch((caught: unknown) => setError(errorMessage(caught)))
  }

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger
          aria-label={`${strings.nav.account}. ${label}`}
          title={label}
          className="relative flex size-10 shrink-0 items-center justify-center rounded-full hover:bg-accent focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
        >
          <svg viewBox="0 0 40 40" className="absolute inset-0 -rotate-90" aria-hidden="true">
            <circle
              cx="20"
              cy="20"
              r={radius}
              fill="none"
              strokeWidth="3"
              className="stroke-primary-ink/25"
            />
            {dash > 0 && (
              <circle
                cx="20"
                cy="20"
                r={radius}
                fill="none"
                strokeWidth="3"
                strokeLinecap="round"
                strokeDasharray={`${dash} ${circumference}`}
                className="stroke-primary-ink transition-all duration-300"
              />
            )}
          </svg>
          <UserRound className="size-4" />
          {score !== null && (
            <span
              aria-hidden="true"
              className="absolute -right-1 -bottom-1 min-w-4 rounded-full bg-primary px-1 text-center text-[9px] leading-4 font-semibold text-primary-foreground tabular-nums"
            >
              {score}
            </span>
          )}
        </DropdownMenuTrigger>
        <DropdownMenuContent side="right" align="end">
          <DropdownMenuLabel>
            {user?.email}
            <span className="block text-xs font-normal text-muted-foreground">{label}</span>
          </DropdownMenuLabel>
          <DropdownMenuItem asChild>
            <Link to="/profile">{strings.nav.profile}</Link>
          </DropdownMenuItem>
          <DropdownMenuItem onSelect={() => run(logout)}>{strings.nav.logout}</DropdownMenuItem>
          {!user?.demo && (
            <DropdownMenuItem onSelect={() => run(logoutAll)}>
              {strings.nav.logoutAll}
            </DropdownMenuItem>
          )}
        </DropdownMenuContent>
      </DropdownMenu>
      {error && (
        <p role="alert" className="max-w-14 text-center text-xs text-destructive">
          {error}
        </p>
      )}
    </>
  )
}

/** How many pages fit in the sidebar; the last slot becomes "More" when they don't all fit. */
function SideLinks() {
  const height = useWindowHeight()
  const { pathname } = useLocation()
  // The sidebar's margins, padding and fixed buttons take SIDEBAR_FIXED px.
  const nav = useNav()
  const slots = Math.floor((height - SIDEBAR_FIXED) / SIDEBAR_SLOT)
  const shown = slots >= nav.length ? nav.length : Math.max(slots - 1, 1)
  const rest = nav.slice(shown)

  return (
    <>
      {nav.slice(0, shown).map(({ to, label, icon: Icon }) => (
        <Tooltip key={to}>
          <TooltipTrigger asChild>
            <NavLink to={to} end={to !== '/admin'} aria-label={label} className={cn(SIDE_LINK)}>
              <Icon className="size-4" />
            </NavLink>
          </TooltipTrigger>
          <TooltipContent side="right">{label}</TooltipContent>
        </Tooltip>
      ))}
      {rest.length > 0 && (
        <DropdownMenu>
          <DropdownMenuTrigger
            aria-label={strings.nav.more}
            title={strings.nav.more}
            aria-current={rest.some((item) => item.to === pathname) ? 'page' : undefined}
            className={cn(SIDE_LINK)}
          >
            <Ellipsis className="size-4" />
          </DropdownMenuTrigger>
          <DropdownMenuContent side="right" align="start">
            {rest.map(({ to, label, icon: Icon }) => (
              <DropdownMenuItem key={to} asChild>
                <NavLink to={to}>
                  <Icon />
                  {label}
                </NavLink>
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
      )}
    </>
  )
}

function DemoBanner() {
  const { user } = useAuth()
  if (!user?.demo) return null
  return (
    <aside className="mx-3 mt-3 flex flex-wrap items-center justify-center gap-x-3 gap-y-2 rounded-xl border bg-card px-3 py-2 text-center text-xs">
      <p>{strings.demo.banner}</p>
      <OwnAccountButton />
    </aside>
  )
}

function ShellInner() {
  const nav = useNav()
  const [quickAddOpen, setQuickAddOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const [activityOpen, setActivityOpen] = useState(false)

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        setSearchOpen((prev) => !prev)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  return (
    <div className="min-h-svh md:pl-20">
      <nav
        aria-label={strings.nav.main}
        className="fixed inset-y-3 left-3 z-20 hidden w-14 flex-col items-center gap-1 rounded-2xl border bg-card py-3 md:flex"
      >
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              size="icon"
              className="shrink-0 rounded-full"
              aria-label={strings.nav.quickAdd}
              onClick={() => setQuickAddOpen(true)}
            >
              <Plus />
            </Button>
          </TooltipTrigger>
          <TooltipContent side="right">{strings.nav.quickAdd}</TooltipContent>
        </Tooltip>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              variant="ghost"
              size="icon"
              aria-label={strings.nav.search}
              onClick={() => setSearchOpen(true)}
            >
              <Search />
            </Button>
          </TooltipTrigger>
          <TooltipContent side="right">{strings.nav.search} (Ctrl+K)</TooltipContent>
        </Tooltip>
        <SideLinks />
        <div className="mt-auto flex flex-col items-center gap-1">
          <NotificationBell />
          <Tooltip>
            <TooltipTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Activity"
                onClick={() => setActivityOpen(true)}
              >
                <History />
              </Button>
            </TooltipTrigger>
            <TooltipContent side="right">Activity &amp; Undo</TooltipContent>
          </Tooltip>
          <ThemeToggle />
          <AccountMenu />
        </div>
      </nav>

      <div className="pb-20 md:pb-0">
        <DemoBanner />
        <Outlet />
      </div>

      <nav
        aria-label={strings.nav.main}
        className="fixed inset-x-0 bottom-0 z-20 flex items-center justify-around border-t bg-card py-1 md:hidden"
      >
        {NAV.slice(0, TABS).map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end
            className="flex flex-col items-center gap-0.5 px-0.5 py-1 text-xs text-muted-foreground aria-[current=page]:font-medium aria-[current=page]:text-foreground"
          >
            <Icon className="size-5" />
            {label}
          </NavLink>
        ))}
        <Button
          size="icon"
          className="rounded-full"
          aria-label={strings.nav.quickAdd}
          onClick={() => setQuickAddOpen(true)}
        >
          <Plus />
        </Button>
        <NotificationBell />
        <DropdownMenu>
          <DropdownMenuTrigger
            className={cn(
              'flex flex-col items-center gap-0.5 px-0.5 py-1 text-xs text-muted-foreground',
            )}
          >
            <Menu className="size-5" />
            {strings.nav.more}
          </DropdownMenuTrigger>
          <DropdownMenuContent side="top" align="end">
            <DropdownMenuItem onSelect={() => setSearchOpen(true)}>
              <Search />
              {strings.nav.search}
            </DropdownMenuItem>
            <DropdownMenuItem onSelect={() => setActivityOpen(true)}>
              <History />
              Activity &amp; Undo
            </DropdownMenuItem>
            {nav.slice(TABS).map(({ to, label, icon: Icon }) => (
              <DropdownMenuItem key={to} asChild>
                <NavLink to={to}>
                  <Icon />
                  {label}
                </NavLink>
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
        <ThemeToggle />
        <AccountMenu />
      </nav>

      <QuickAddDialog open={quickAddOpen} onOpenChange={setQuickAddOpen} />
      <CommandPaletteDialog
        open={searchOpen}
        onOpenChange={setSearchOpen}
        navItems={nav.map(({ to, label }) => ({ to, label }))}
        onQuickAdd={() => setQuickAddOpen(true)}
        onOpenActivity={() => setActivityOpen(true)}
      />
      <ActivityDrawer open={activityOpen} onOpenChange={setActivityOpen} />
      <CompanionDock />
      <FocusAlarm />
    </div>
  )
}

export function AppShell() {
  const { user } = useAuth()
  const now = useNow(15_000)

  if (!user) return null
  return (
    <DayProvider date={todayIn(user.timezone, now)}>
      <NotificationsProvider>
        <ShellInner />
      </NotificationsProvider>
    </DayProvider>
  )
}
