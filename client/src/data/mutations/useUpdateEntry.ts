import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetEntry } from "../../lib/api";

export type UpdateEntryPayload = {
  id: number;
  minutes: number;
  description?: string;
};

/**
 * Update an existing timesheet entry (minutes / description).
 */
export function useUpdateEntry(weekStart: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: UpdateEntryPayload) =>
      api<TimesheetEntry>(
        `/api/v1/timesheets/entries/${id}`,
        { body: JSON.stringify(body) },
        "PATCH",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["timesheet-entries", weekStart],
      });
    },
  });
}
