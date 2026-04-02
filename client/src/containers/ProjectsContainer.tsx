import { useState } from "react";
import Box from "@mui/material/Box";
import {
  useProjects,
  useClients,
  useCreateProject,
  useUpdateProject,
} from "../data";
import { ProjectForm, ProjectList } from "../components/projects";

type ProjectDraft = { name: string; is_active: boolean };

/**
 * ProjectsContainer – wires data layer to project components.
 */
export function ProjectsContainer() {
  const { data: projects = [], isLoading } = useProjects();
  const { data: clients = [] } = useClients();
  const createProject = useCreateProject();
  const updateProject = useUpdateProject();
  const [drafts, setDrafts] = useState<Record<number, ProjectDraft>>({});

  return (
    <Box
      sx={{ display: "flex", flexDirection: "column", gap: 3 }}
      data-testid="projects-page"
    >
      <ProjectForm
        clients={clients}
        isSubmitting={createProject.isPending}
        onSubmit={(payload) => createProject.mutate(payload)}
      />
      <ProjectList
        projects={projects}
        clients={clients}
        isLoading={isLoading}
        drafts={drafts}
        isSaving={updateProject.isPending}
        onDraftChange={(id, draft) =>
          setDrafts((prev) => ({ ...prev, [id]: draft }))
        }
        onSave={(id) => {
          const draft = drafts[id];
          if (!draft) return;
          updateProject.mutate({
            id,
            name: draft.name,
            is_active: draft.is_active,
          });
        }}
      />
    </Box>
  );
}
