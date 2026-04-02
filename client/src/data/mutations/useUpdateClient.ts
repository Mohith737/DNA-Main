import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Client } from "../../lib/api";

export type UpdateClientPayload = {
  id: number;
  name: string;
  is_active: boolean;
};

/**
 * Update an existing client.
 */
export function useUpdateClient() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, ...body }: UpdateClientPayload) =>
      api<Client>(
        `/api/v1/clients/${id}`,
        { body: JSON.stringify(body) },
        "PATCH",
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["clients"] });
    },
  });
}
