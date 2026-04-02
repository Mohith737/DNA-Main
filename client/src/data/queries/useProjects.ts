import { useQuery } from "@tanstack/react-query";
import { api } from "../../lib/api";
import type { Project } from "../../lib/api";

/**
 * Fetch all projects.
 */
export function useProjects() {
  return useQuery({
    queryKey: ["projects"],
    queryFn: () => api<Project[]>("/api/v1/projects"),
  });
}
