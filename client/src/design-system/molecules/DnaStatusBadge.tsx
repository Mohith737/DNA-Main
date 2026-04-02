import { DnaChip } from "../atoms/DnaChip";

type StatusConfig = {
  label: string;
  color: "success" | "warning" | "error" | "info" | "default";
};

const STATUS_MAP: Record<string, StatusConfig> = {
  draft: { label: "Draft", color: "warning" },
  submitted: { label: "Submitted", color: "success" },
  approved: { label: "Approved", color: "success" },
  rejected: { label: "Rejected", color: "error" },
  active: { label: "Active", color: "success" },
  inactive: { label: "Inactive", color: "default" },
};

type DnaStatusBadgeProps = {
  /** Status key – maps to a predefined color / label. */
  status: string;
  /** Override the display label (default: capitalised status). */
  label?: string;
  "data-testid"?: string;
};

/**
 * DnaStatusBadge – colour-coded status chip.
 *
 * Maps a status string to a colour and label. Unknown statuses
 * render with the "default" chip colour.
 */
export function DnaStatusBadge({
  status,
  label,
  ...rest
}: DnaStatusBadgeProps) {
  const config = STATUS_MAP[status.toLowerCase()] ?? {
    label: status,
    color: "default" as const,
  };

  return <DnaChip label={label ?? config.label} color={config.color} {...rest} />;
}
