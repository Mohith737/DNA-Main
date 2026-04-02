import Button, { type ButtonProps } from "@mui/material/Button";

/**
 * DnaButton – primary action component.
 *
 * Defaults to `variant="contained"` and `color="secondary"` (dark slate)
 * matching the existing DNA brand. Override via standard MUI props.
 */
export function DnaButton(props: ButtonProps) {
  return <Button variant="contained" color="secondary" {...props} />;
}
