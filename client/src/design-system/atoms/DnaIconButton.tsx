import IconButton, { type IconButtonProps } from "@mui/material/IconButton";

/**
 * DnaIconButton – icon-only action button.
 *
 * Defaults to `size="small"` for compact table actions.
 */
export function DnaIconButton(props: IconButtonProps) {
  return <IconButton size="small" {...props} />;
}
