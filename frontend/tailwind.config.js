/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#0d0f12",
        panel: "#13161c",
        inset: "#181c24",
        active: "#212632",
        borderPri: "#2b3140",
        borderSub: "#1a1e27",
        consoleGold: "#e2b342",
        consoleAmber: "#d97706",
        risk: {
          normal: "#10b981",
          warning: "#f59e0b",
          critical: "#ef4444"
        }
      },
      fontFamily: {
        sans: ['Space Grotesk', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'IBM Plex Mono', 'Courier New', 'monospace']
      }
    },
  },
  plugins: [],
}
