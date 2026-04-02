import { DnaButton } from "../../design-system";

/**
 * Button that redirects to Google OAuth login.
 */
export function GoogleLoginButton() {
  return (
    <DnaButton
      variant="outlined"
      color="inherit"
      fullWidth
      onClick={() => {
        window.location.href = "/auth/login/google";
      }}
      data-testid="login-google"
      sx={{ borderColor: "divider", color: "text.primary" }}
    >
      Continue with Google
    </DnaButton>
  );
}
