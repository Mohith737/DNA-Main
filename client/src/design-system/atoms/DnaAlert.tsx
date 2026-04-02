import Alert, { type AlertProps } from "@mui/material/Alert";

/**
 * DnaAlert – contextual feedback banner.
 *
 * Defaults to `variant="outlined"` for a lighter visual weight.
 */
export function DnaAlert(props: AlertProps) {
  return <Alert variant="outlined" {...props} />;
}
