import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { DnaButton, DnaStatusBadge, DnaCard } from "../../design-system";

type TimesheetWeekHeaderProps = {
  weekLabel: string;
  status: string;
  totalMinutes: number;
  isSubmitting: boolean;
  onSubmit: () => void;
};

/**
 * Displays the current week summary: date range, status badge,
 * total minutes, and the "Submit week" button.
 */
export function TimesheetWeekHeader({
  weekLabel,
  status,
  totalMinutes,
  isSubmitting,
  onSubmit,
}: TimesheetWeekHeaderProps) {
  const isSubmitted = status === "submitted";

  return (
    <DnaCard data-testid="timesheet-week-header">
      <Box
        sx={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 2,
        }}
      >
        <Box>
          <Typography variant="h6">This Week</Typography>
          <Typography variant="body2" color="text.secondary">
            {weekLabel}
          </Typography>
        </Box>

        <Box sx={{ display: "flex", alignItems: "center", gap: 1.5 }}>
          <DnaStatusBadge status={status} data-testid="timesheet-status" />
          <DnaButton
            size="small"
            onClick={onSubmit}
            disabled={isSubmitted || isSubmitting}
            data-testid="timesheet-submit-week"
          >
            {isSubmitting ? "Submitting\u2026" : "Submit week"}
          </DnaButton>
        </Box>
      </Box>

      <Typography
        variant="body2"
        color="text.secondary"
        sx={{ mt: 1.5 }}
        data-testid="timesheet-summary"
      >
        Total: {totalMinutes} minutes
      </Typography>
    </DnaCard>
  );
}
