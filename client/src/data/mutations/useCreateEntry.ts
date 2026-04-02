import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetEntry } from "../../lib/api";

export type CreateEntryPayload = {
  project_id: number;
  work_date: string;
  minutes: number;
  description?: string;
};

/**
 * Create a new timesheet entry.
 */
export function useCreateEntry(weekStart: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateEntryPayload) =>
      api<TimesheetEntry>(
        "/api/v1/timesheets/entries",
        { body: JSON.stringify(payload) },
        "POST",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["timesheet-entries", weekStart],
      });
    },
  });
}
