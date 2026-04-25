
/** @type {import('tailwindcss').Config} */
export default {
  content: [
  './index.html',
  './src/**/*.{js,ts,jsx,tsx}'
],
  theme: {
    extend: {
      colors: {
        brand: {
          dark: '#030712', // Richer near-black with blue undertone
          darker: '#02040A',
          darkLight: '#111827',
          blue: '#3B82F6', // Electric blue
          blueLight: '#60A5FA',
          gold: '#FBBF24', // Warm amber
          goldLight: '#FCD34D',
          red: '#EF4444', // Accent red
          redLight: '#F87171',
          emerald: '#10B981', // Success
          emeraldLight: '#34D399',
        }
      },
      fontFamily: {
        sans: ['Cairo', 'sans-serif'],
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'float': 'float 6s ease-in-out infinite',
        'shimmer': 'shimmer 2s linear infinite',
        'mesh-move': 'mesh-move 15s ease-in-out infinite alternate',
        'glow-pulse': 'glow-pulse 3s ease-in-out infinite alternate',
        'blink': 'blink 1s step-end infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-20px)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        'mesh-move': {
          '0%': { transform: 'translate(0, 0) scale(1)' },
          '50%': { transform: 'translate(5%, 5%) scale(1.05)' },
          '100%': { transform: 'translate(-5%, -5%) scale(0.95)' },
        },
        'glow-pulse': {
          '0%': { opacity: 0.5, transform: 'scale(1)' },
          '100%': { opacity: 0.8, transform: 'scale(1.1)' },
        },
        blink: {
          '0%, 100%': { opacity: 1 },
          '50%': { opacity: 0 },
        }
      },
      backgroundImage: {
        'gradient-radial': 'radial-gradient(var(--tw-gradient-stops))',
      }
    },
  },
  plugins: [],
}
