import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { TimesheetWeek } from "../../lib/api";

/**
 * Submit a timesheet week (changes status from draft → submitted).
 */
export function useSubmitWeek(weekStart: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () =>
      api<TimesheetWeek>(
        `/api/v1/timesheets/weeks/${weekStart}/submit`,
        { body: "{}" },
        "POST",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: ["timesheet-weeks", weekStart],
      });
    },
  });
}
