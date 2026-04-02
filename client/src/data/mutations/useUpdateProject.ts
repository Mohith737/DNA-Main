import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Project } from "../../lib/api";

export type UpdateProjectPayload = {
  id: number;
  name: string;
  is_active: boolean;
};

/**
 * Update an existing project.
 */
export function useUpdateProject() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: UpdateProjectPayload) =>
      api<Project>(
        `/api/v1/projects/${id}`,
        { body: JSON.stringify(body) },
        "PATCH",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["projects"] });
    },
  });
}
