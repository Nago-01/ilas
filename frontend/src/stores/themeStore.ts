import { create } from 'zustand'
import { persist } from 'zustand/middleware'

type Theme = 'light' | 'dark' | 'system'

interface ThemeState {
  theme: Theme
  setTheme: (theme: Theme) => void
  toggleTheme: () => void
}

const getSystemTheme = (): 'light' | 'dark' => {
  if (typeof window !== 'undefined') {
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  }
  return 'light'
}

export const useThemeStore = create<ThemeState>()(
  persist(
    (set, get) => ({
      theme: 'system',
      setTheme: (theme) => {
        const effectiveTheme = theme === 'system' ? getSystemTheme() : theme
        document.documentElement.classList.toggle('dark', effectiveTheme === 'dark')
        set({ theme })
      },
      toggleTheme: () => {
        const current = get().theme
        const newTheme = current === 'dark' ? 'light' : 'dark'
        document.documentElement.classList.toggle('dark', newTheme === 'dark')
        set({ theme: newTheme })
      },
    }),
    {
      name: 'ilas-theme',
      onRehydrateStorage: () => (state) => {
        if (state) {
          const effectiveTheme = state.theme === 'system' ? getSystemTheme() : state.theme
          document.documentElement.classList.toggle('dark', effectiveTheme === 'dark')
        }
      },
    }
  )
)

if (typeof window !== 'undefined') {
  const stored = localStorage.getItem('ilas-theme')
  if (stored) {
    const { state } = JSON.parse(stored)
    const effectiveTheme = state?.theme === 'system' ? getSystemTheme() : state?.theme
    document.documentElement.classList.toggle('dark', effectiveTheme === 'dark')
  }
}
