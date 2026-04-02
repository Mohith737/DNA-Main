import TextField, { type TextFieldProps } from "@mui/material/TextField";

/**
 * DnaTextField – standard text input.
 *
 * Wraps MUI TextField with consistent sizing defaults.
 * Supports all standard TextField props including `type="date"` and `type="number"`.
 */
export function DnaTextField(props: TextFieldProps) {
  return <TextField size="small" {...props} />;
}
