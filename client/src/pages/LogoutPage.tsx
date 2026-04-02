import { useEffect } from "react";
import { useMutation } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import Typography from "@mui/material/Typography";
import { api, clearCsrfToken } from "../lib/api";

/**
 * LogoutPage – triggers logout on mount and redirects to /login.
 */
export function LogoutPage() {
  const navigate = useNavigate();

  const logout = useMutation({
    mutationFn: () =>
      api<{ redirect: string }>("/auth/logout", { body: "{}" }, "POST"),
    onSettled: () => {
      clearCsrfToken();
      navigate("/login", { replace: true });
    },
  });

  useEffect(() => {
    logout.mutate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: 2,
      }}
    >
      <CircularProgress size={24} />
      <Typography variant="body2" color="text.secondary">
        Signing out…
      </Typography>
    </Box>
  );
}
