import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        background: "#0A0A0B",
        surface: "#141416",
        surfaceMuted: "#1C1C1F",
        border: "#2A2A2E",
        gold: {
          DEFAULT: "#D4AF37",
          light: "#E8C766",
          dark: "#A8862B",
        },
        buy: "#16C784",
        sell: "#EA3943",
      },
      fontFamily: {
        sans: ["var(--font-inter)", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
