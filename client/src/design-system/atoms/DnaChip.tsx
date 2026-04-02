import Chip, { type ChipProps } from "@mui/material/Chip";

/**
 * DnaChip – small labelled badge.
 *
 * Used for statuses, tags, and categorical labels.
 * Defaults to `size="small"`.
 */
export function DnaChip(props: ChipProps) {
  return <Chip size="small" {...props} />;
}
