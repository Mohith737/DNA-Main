import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";

type DnaPageHeaderProps = {
  /** Page title. */
  title: string;
  /** Optional subtitle / description. */
  subtitle?: string;
  /** Action area rendered on the right (buttons, status chips, etc.). */
  actions?: ReactNode;
};

/**
 * DnaPageHeader – page-level title bar.
 *
 * Renders a title, optional subtitle, and a right-aligned action area.
 */
export function DnaPageHeader({ title, subtitle, actions }: DnaPageHeaderProps) {
  return (
    <Box
      sx={{
        display: "flex",
        flexWrap: "wrap",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 2,
        mb: 3,
      }}
    >
      <Box>
        <Typography variant="h5" color="text.primary">
          {title}
        </Typography>
        {subtitle && (
          <Typography variant="body2" color="text.secondary">
            {subtitle}
          </Typography>
        )}
      </Box>
      {actions && (
        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
          {actions}
        </Box>
      )}
    </Box>
  );
}
