import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Client } from "../../lib/api";

/**
 * Fetch all clients.
 */
export function useClients() {
  return useQuery({
    queryKey: ["clients"],
    queryFn: () => api<Client[]>("/api/v1/clients"),
  });
}
