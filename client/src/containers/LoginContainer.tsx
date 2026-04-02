import { Navigate } from "react-router-dom";
import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import CircularProgress from "@mui/material/CircularProgress";
import { useAuth } from "../lib/auth";
import { DnaCard } from "../design-system";
import { GoogleLoginButton } from "../components/login";

/**
 * LoginContainer – manages auth state and renders login UI.
 */
export function LoginContainer() {
  const { data: user, isLoading } = useAuth();

  if (!isLoading && user) {
    return <Navigate to="/" replace />;
  }

  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        px: 3,
        py: 8,
      }}
    >
      <DnaCard sx={{ maxWidth: 480, width: "100%", p: 5 }}>
        <Box sx={{ mb: 4 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            DNA
          </Typography>
          <Typography
            variant="h5"
            sx={{
              background: "linear-gradient(90deg, #2563eb, #6366f1, #10b981)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}
          >
            Employee portal, starting with timesheets
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Sign in to manage your time entries. More modules are coming soon.
          </Typography>
        </Box>

        {isLoading ? (
          <Box sx={{ display: "flex", justifyContent: "center", py: 4 }}>
            <CircularProgress size={24} />
          </Box>
        ) : (
          <Box
            sx={{ display: "flex", flexDirection: "column", gap: 2 }}
            data-testid="login-panel"
          >
            <GoogleLoginButton />
          </Box>
        )}
      </DnaCard>
    </Box>
  );
}
