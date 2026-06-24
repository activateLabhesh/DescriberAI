/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['Georgia', 'serif'],
        body: ['ui-sans-serif', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        panel: '0 24px 80px rgba(15, 23, 42, 0.18)',
      },
      colors: {
        ink: '#0c1728',
        parchment: '#f5efe2',
        ember: '#bf5b3d',
        brass: '#876445',
      },
    },
  },
  plugins: [],
}
