/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      colors: {
        navy: {
          50: '#f0f4ff',
          100: '#e0eaff',
          900: '#0f172a',
          950: '#080f1f',
        },
        pulse: {
          blue: '#0ea5e9',
          teal: '#14b8a6',
        }
      }
    }
  },
  plugins: []
}
