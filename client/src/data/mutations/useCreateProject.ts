import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Project } from "../../lib/api";

export type CreateProjectPayload = {
  client_id: number;
  name: string;
  is_active: boolean;
};

/**
 * Create a new project.
 */
export function useCreateProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateProjectPayload) =>
      api<Project>(
        "/api/v1/projects",
        { body: JSON.stringify(payload) },
        "POST",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });
}
