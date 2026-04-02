import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";

/**
 * Delete a timesheet entry.
 */
export function useDeleteEntry(weekStart: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (entryId: number) =>
      api<{ status: string }>(
        `/api/v1/timesheets/entries/${entryId}`,
        {},
        "DELETE",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["timesheet-entries", weekStart],
      });
    },
  });
}
