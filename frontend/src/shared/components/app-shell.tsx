import {
  BookOpen,
  CalendarDays,
  ClipboardCheck,
  HeartPulse,
  House,
  Menu,
  Moon,
  Mountain,
  NotebookPen,
  Plus,
  Search,
  Settings,
  Sun,
  UserRound,
  Users,
  Wallet,
  type LucideIcon,
} from 'lucide-react'
import { useTheme } from 'next-themes'
import { useState } from 'react'
import { NavLink, Outlet } from 'react-router'
import { Button } from '@/shared/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuTrigger,
} from '@/shared/components/ui/dropdown-menu'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/shared/components/ui/tooltip'
import { useAuth } from '@/shared/hooks/use-auth'
import { errorMessage } from '@/shared/lib/error-message'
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
  { to: '/settings', label: strings.nav.settings, icon: Settings },
]
const TABS = 4 // the rest go under "More" on small screens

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

function AccountMenu() {
  const { user, logout, logoutAll } = useAuth()
  const [error, setError] = useState<string | null>(null)

  function run(action: () => Promise<void>) {
    setError(null)
    action().catch((caught: unknown) => setError(errorMessage(caught)))
  }

  return (
    <>
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button variant="ghost" size="icon" aria-label={strings.nav.account}>
            <UserRound />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent side="right" align="end">
          <DropdownMenuLabel>{user?.email}</DropdownMenuLabel>
          <DropdownMenuItem onSelect={() => run(logout)}>{strings.nav.logout}</DropdownMenuItem>
          <DropdownMenuItem onSelect={() => run(logoutAll)}>
            {strings.nav.logoutAll}
          </DropdownMenuItem>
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

export function AppShell() {
  return (
    <div className="min-h-svh bg-muted/40 md:pl-20">
      <nav
        aria-label={strings.nav.main}
        className="fixed inset-y-3 left-3 z-20 hidden w-14 flex-col items-center gap-1 overflow-y-auto rounded-2xl border bg-card py-3 md:flex"
      >
        {/* Quick add and search are not built yet. */}
        <Button
          size="icon"
          className="shrink-0 rounded-full"
          aria-label={strings.nav.quickAdd}
          disabled
        >
          <Plus />
        </Button>
        <Button variant="ghost" size="icon" aria-label={strings.nav.search} disabled>
          <Search />
        </Button>
        {NAV.map(({ to, label, icon: Icon }) => (
          <Tooltip key={to}>
            <TooltipTrigger asChild>
              <NavLink
                to={to}
                end
                aria-label={label}
                className="flex size-9 shrink-0 items-center justify-center rounded-lg text-muted-foreground hover:bg-accent aria-[current=page]:bg-primary aria-[current=page]:text-primary-foreground"
              >
                <Icon className="size-4" />
              </NavLink>
            </TooltipTrigger>
            <TooltipContent side="right">{label}</TooltipContent>
          </Tooltip>
        ))}
        <div className="mt-auto flex flex-col items-center gap-1">
          <ThemeToggle />
          <AccountMenu />
          <span
            title={strings.nav.dayScore}
            aria-label={strings.nav.dayScore}
            className="flex size-9 items-center justify-center rounded-full border-2 text-xs text-muted-foreground"
          >
            –
          </span>
        </div>
      </nav>

      <div className="pb-20 md:pb-0">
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
            className="flex flex-col items-center gap-0.5 px-2 py-1 text-xs text-muted-foreground aria-[current=page]:font-medium aria-[current=page]:text-foreground"
          >
            <Icon className="size-5" />
            {label}
          </NavLink>
        ))}
        <DropdownMenu>
          <DropdownMenuTrigger
            className={cn(
              'flex flex-col items-center gap-0.5 px-2 py-1 text-xs text-muted-foreground',
            )}
          >
            <Menu className="size-5" />
            {strings.nav.more}
          </DropdownMenuTrigger>
          <DropdownMenuContent side="top" align="end">
            {NAV.slice(TABS).map(({ to, label, icon: Icon }) => (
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
    </div>
  )
}
