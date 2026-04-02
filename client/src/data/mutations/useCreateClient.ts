import { useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Client } from "../../lib/api";

export type CreateClientPayload = {
  name: string;
  is_active: boolean;
};

/**
 * Create a new client.
 */
export function useCreateClient() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: CreateClientPayload) =>
      api<Client>("/api/v1/clients", { body: JSON.stringify(payload) }, "POST"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["clients"] });
    },
  });
}
