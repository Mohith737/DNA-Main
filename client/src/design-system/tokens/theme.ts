import { createTheme } from "@mui/material/styles";

/**
 * DNA Design System – Theme Tokens
 *
 * Palette mirrors the existing Tailwind slate / indigo / emerald palette
 * so the transition from the old UI is visually seamless.
 */
const theme = createTheme({
  palette: {
    primary: {
      main: "#4f46e5", // indigo-600
      light: "#818cf8", // indigo-400
      dark: "#3730a3", // indigo-800
      contrastText: "#ffffff",
    },
    secondary: {
      main: "#0f172a", // slate-900
      light: "#334155", // slate-700
      dark: "#020617", // slate-950
      contrastText: "#ffffff",
    },
    success: {
      main: "#059669", // emerald-600
      light: "#6ee7b7", // emerald-300
      dark: "#065f46", // emerald-800
    },
    warning: {
      main: "#d97706", // amber-600
      light: "#fcd34d", // amber-300
      dark: "#92400e", // amber-800
    },
    error: {
      main: "#dc2626", // rose-600
      light: "#fca5a5", // rose-300
      dark: "#991b1b", // rose-800
    },
    background: {
      default: "#f1f5f9", // slate-100
      paper: "#ffffff",
    },
    text: {
      primary: "#0f172a", // slate-900
      secondary: "#64748b", // slate-500
    },
    divider: "#e2e8f0", // slate-200
  },

  typography: {
    fontFamily: [
      "Inter",
      "system-ui",
      "-apple-system",
      "BlinkMacSystemFont",
      '"Segoe UI"',
      "Roboto",
      "sans-serif",
    ].join(","),
    h4: { fontWeight: 700, fontSize: "1.5rem" },
    h5: { fontWeight: 600, fontSize: "1.25rem" },
    h6: { fontWeight: 600, fontSize: "1.125rem" },
    subtitle1: { fontWeight: 600, fontSize: "0.875rem" },
    subtitle2: {
      fontWeight: 600,
      fontSize: "0.75rem",
      letterSpacing: "0.05em",
      textTransform: "uppercase" as const,
    },
    body1: { fontSize: "0.875rem" },
    body2: { fontSize: "0.8125rem" },
    button: { fontWeight: 600, textTransform: "none" as const },
  },

  shape: {
    borderRadius: 8,
  },

  components: {
    MuiButton: {
      defaultProps: { disableElevation: true },
      styleOverrides: {
        root: { borderRadius: 8, textTransform: "none" as const },
        sizeSmall: { fontSize: "0.75rem", padding: "4px 12px" },
      },
    },
    MuiPaper: {
      defaultProps: { variant: "outlined" },
      styleOverrides: {
        outlined: { borderColor: "#e2e8f0", borderRadius: 16 },
      },
    },
    MuiTextField: {
      defaultProps: { size: "small", variant: "outlined" },
    },
    MuiSelect: {
      defaultProps: { size: "small" },
    },
    MuiChip: {
      styleOverrides: {
        root: { fontWeight: 600, fontSize: "0.75rem" },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        head: {
          fontWeight: 600,
          fontSize: "0.75rem",
          textTransform: "uppercase" as const,
          letterSpacing: "0.05em",
          color: "#64748b",
        },
      },
    },
    MuiAppBar: {
      defaultProps: { elevation: 0 },
      styleOverrides: {
        root: {
          backgroundColor: "rgba(255,255,255,0.85)",
          backdropFilter: "blur(8px)",
          borderBottom: "1px solid #e2e8f0",
        },
      },
    },
    MuiDialog: {
      styleOverrides: {
        paper: { borderRadius: 16 },
      },
    },
  },
});

export default theme;
