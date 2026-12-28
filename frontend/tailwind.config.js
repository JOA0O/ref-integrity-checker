import styleGuide from './resources/style-guide.json' with { type: 'json' };

/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: styleGuide.colors,
      fontFamily: styleGuide.fontFamily,
      borderRadius: styleGuide.borderRadius,
    },
  },
  plugins: [],
};
