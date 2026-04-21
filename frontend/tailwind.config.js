/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: { DEFAULT: "#0a0a0b", elevated: "#141417", surface: "#1c1c21" },
        border: { DEFAULT: "#2a2a31", subtle: "#1e1e24", strong: "#3a3a45" },
        ink: { DEFAULT: "#e8e8ea", muted: "#9a9aa4", dim: "#5e5e68" },
        gold: { DEFAULT: "#d4a853", deep: "#b08838", light: "#e5c785" },
        emerald: { DEFAULT: "#3fb98b", deep: "#2a8863" },
        rust: { DEFAULT: "#e8654a", deep: "#b8442d" },
        amber: { DEFAULT: "#e8a14a" },
        violet: { DEFAULT: "#9d7cd8" },
      },
      fontFamily: {
        display: ['"JetBrains Mono"', "ui-monospace", "monospace"],
        sans: ['"Geist"', "ui-sans-serif", "system-ui"],
        mono: ['"JetBrains Mono"', "ui-monospace", "monospace"],
      },
      fontSize: {
        "2xs": "0.6875rem",
      },
      animation: {
        "pulse-slow": "pulse 3s ease-in-out infinite",
        "fade-in": "fadeIn 0.3s ease-out",
        "slide-up": "slideUp 0.4s ease-out",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0" },
          "100%": { opacity: "1" },
        },
        slideUp: {
          "0%": { transform: "translateY(8px)", opacity: "0" },
          "100%": { transform: "translateY(0)", opacity: "1" },
        },
      },
      backgroundImage: {
        "gold-gradient": "linear-gradient(135deg, #d4a853 0%, #b08838 100%)",
        "grid-pattern":
          "linear-gradient(rgba(212,168,83,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(212,168,83,0.05) 1px, transparent 1px)",
      },
      boxShadow: {
        glow: "0 0 20px rgba(212,168,83,0.15)",
        "glow-emerald": "0 0 20px rgba(63,185,139,0.2)",
      },
    },
  },
  plugins: [],
};
