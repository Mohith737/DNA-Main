import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetWeek } from "../../lib/api";

/**
 * Fetch timesheet week statuses for a given date range.
 */
export function useTimesheetWeeks(weekStart: string) {
  return useQuery({
    queryKey: ["timesheet-weeks", weekStart],
    queryFn: () =>
      api<TimesheetWeek[]>(
        `/api/v1/timesheets/weeks?from=${weekStart}&to=${weekStart}`,
      ),
  });
}
