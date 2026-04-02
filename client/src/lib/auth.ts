import { useQuery } from "@tanstack/react-query";
import { api } from "./api";
import type { User } from "./api";

export const useAuth = () => {
  return useQuery({
    queryKey: ["me"],
    queryFn: async () => {
      try {
        return await api<User>("/auth/me");
      } catch {
        return null;
      }
    },
    retry: false,
  });
};
