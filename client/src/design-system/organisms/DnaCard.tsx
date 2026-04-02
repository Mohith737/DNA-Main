import Paper, { type PaperProps } from "@mui/material/Paper";

/**
 * DnaCard – section card.
 *
 * Wraps MUI Paper with consistent padding for content sections.
 * Use `DnaSection` if you also want a title bar built-in.
 */
export function DnaCard({ sx, children, ...rest }: PaperProps) {
  return (
    <Paper sx={{ p: 3, ...sx }} {...rest}>
      {children}
    </Paper>
  );
}
