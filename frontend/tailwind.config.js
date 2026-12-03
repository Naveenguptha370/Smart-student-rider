/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        display: ['Plus Jakarta Sans', 'Inter', 'system-ui', 'sans-serif'],
        serif: ['Cormorant Garamond', 'Georgia', 'serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'monospace'],
      },
      colors: {
        canvas: '#F8F7F4',
        surface: '#FFFFFF',
        subtle: '#F1EFEA',
        ink: '#18181B',
        muted: '#64748B',
        hairline: '#E6E4DD',
        mobility: {
          50: '#F0FDFA',
          100: '#CCFBF1',
          200: '#99F6E4',
          500: '#14B8A6',
          600: '#0D9488',
          700: '#0F766E',
          800: '#115E59',
          900: '#134E4A',
        },
      },
      boxShadow: {
        soft: '0 1px 2px rgba(24,24,27,0.04), 0 4px 14px rgba(24,24,27,0.04)',
        panel: '0 8px 30px rgba(24,24,27,0.07)',
      },
    },
  },
  plugins: [],
}
