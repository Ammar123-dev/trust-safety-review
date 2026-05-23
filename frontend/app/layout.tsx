import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Trust & Safety Review',
  description: 'AI-assisted campaign review system',
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="bg-slate-50 text-slate-900 antialiased">
        <header className="border-b border-slate-200 bg-white">
          <div className="mx-auto max-w-6xl px-4 sm:px-6 flex items-center gap-3 h-14">
            <div className="h-6 w-6 rounded bg-slate-800 flex items-center justify-center">
              <span className="text-white text-xs font-bold">T</span>
            </div>
            <span className="font-semibold text-slate-800 text-sm">Trust &amp; Safety Review</span>
            <nav className="ml-4 flex gap-4 text-sm text-slate-500">
              <a href="/" className="hover:text-slate-800">Campaign Queue</a>
              <a href="/eval/" className="hover:text-slate-800">Evaluation</a>
            </nav>
          </div>
        </header>
        <main className="mx-auto max-w-6xl px-4 sm:px-6 py-8">
          {children}
        </main>
      </body>
    </html>
  )
}
