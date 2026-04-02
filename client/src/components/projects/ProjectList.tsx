import Typography from "@mui/material/Typography";
import {
  DnaButton,
  DnaTextField,
  DnaCheckbox,
  DnaSection,
  DnaTable,
  DnaTableRow,
  DnaTableCell,
  DnaSkeleton,
} from "../../design-system";
import type { Client, Project } from "../../lib/api";

type ProjectDraft = { name: string; is_active: boolean };

type ProjectListProps = {
  projects: Project[];
  clients: Client[];
  isLoading: boolean;
  drafts: Record<number, ProjectDraft>;
  isSaving: boolean;
  onDraftChange: (projectId: number, draft: ProjectDraft) => void;
  onSave: (projectId: number) => void;
};

const COLUMNS = [
  { key: "client", label: "Client", width: "20%" },
  { key: "name", label: "Name" },
  { key: "active", label: "Active", width: 100 },
  { key: "actions", label: "", width: 80, align: "right" as const },
];

/**
 * Renders the list of projects with inline editing.
 */
export function ProjectList({
  projects,
  clients,
  isLoading,
  drafts,
  isSaving,
  onDraftChange,
  onSave,
}: ProjectListProps) {
  const clientMap = new Map(clients.map((c) => [c.id, c.name]));

  return (
    <DnaSection title="Projects">
      {isLoading ? (
        <>
          <DnaSkeleton height={40} sx={{ mb: 1 }} />
          <DnaSkeleton height={40} sx={{ mb: 1 }} />
          <DnaSkeleton height={40} />
        </>
      ) : projects.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No projects yet.
        </Typography>
      ) : (
        <DnaTable columns={COLUMNS} data-testid="projects-table">
          {projects.map((project) => {
            const draft = drafts[project.id] ?? project;
            return (
              <DnaTableRow
                key={project.id}
                data-testid={`project-row-${project.id}`}
              >
                <DnaTableCell>
                  <Typography variant="subtitle2" color="text.secondary">
                    {clientMap.get(project.client_id) ??
                      `Client ${project.client_id}`}
                  </Typography>
                </DnaTableCell>
                <DnaTableCell>
                  <DnaTextField
                    value={draft.name}
                    onChange={(e) =>
                      onDraftChange(project.id, {
                        ...draft,
                        name: e.target.value,
                      })
                    }
                    fullWidth
                    data-testid={`project-name-input-${project.id}`}
                  />
                </DnaTableCell>
                <DnaTableCell>
                  <DnaCheckbox
                    label="Active"
                    checked={draft.is_active}
                    onChange={(e) =>
                      onDraftChange(project.id, {
                        ...draft,
                        is_active: (e.target as HTMLInputElement).checked,
                      })
                    }
                    data-testid={`project-active-toggle-${project.id}`}
                  />
                </DnaTableCell>
                <DnaTableCell align="right">
                  <DnaButton
                    size="small"
                    variant="outlined"
                    color="inherit"
                    onClick={() => onSave(project.id)}
                    disabled={isSaving}
                    data-testid={`project-save-${project.id}`}
                  >
                    Save
                  </DnaButton>
                </DnaTableCell>
              </DnaTableRow>
            );
          })}
        </DnaTable>
      )}
    </DnaSection>
  );
}
