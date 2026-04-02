import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetEntry } from "../../lib/api";

/**
 * Fetch timesheet entries for a given date range.
 */
export function useTimesheetEntries(weekStart: string, weekEnd: string) {
  return useQuery({
    queryKey: ["timesheet-entries", weekStart],
    queryFn: () =>
      api<TimesheetEntry[]>(
        `/api/v1/timesheets/entries?from=${weekStart}&to=${weekEnd}`,
      ),
  });
}
