import { AudioLines } from 'lucide-react'
import type { ReactNode } from 'react'
import { DayIllustration } from '@/shared/components/day-illustration'
import { strings } from '@/shared/lib/strings'

interface AuthLayoutProps {
  children: ReactNode
}

/** Two-column layout from the shadcn login-02 / signup-02 blocks. */
export function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <div className="grid min-h-svh lg:h-svh lg:grid-cols-2 lg:grid-rows-1">
      <div className="flex min-h-0 flex-col gap-2 overflow-y-auto p-4 md:px-8 md:py-3">
        <div className="flex justify-center gap-2 md:justify-start">
          <span className="flex items-center gap-2 font-medium">
            <span className="flex size-6 items-center justify-center rounded-md bg-primary text-primary-foreground">
              <AudioLines className="size-4" />
            </span>
            {strings.appName}
          </span>
        </div>
        <main className="flex flex-1 items-center justify-center">
          <div className="w-full max-w-xs">{children}</div>
        </main>
      </div>
      <DayIllustration />
    </div>
  )
}
