import Box from "@mui/material/Box";
import MenuItem from "@mui/material/MenuItem";
import { type FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import Typography from "@mui/material/Typography";
import {
  DnaButton,
  DnaTextField,
  DnaSelect,
  DnaSection,
  DnaFormField,
} from "../../design-system";
import type { Project } from "../../lib/api";

type TimesheetEntryFormProps = {
  projects: Project[];
  weekStart: string;
  weekEnd: string;
  isDisabled: boolean;
  isSubmitting: boolean;
  onSubmit: (payload: {
    project_id: number;
    work_date: string;
    minutes: number;
    description?: string;
  }) => void;
};

/**
 * Form for creating a new timesheet entry.
 * Stateless — all state managed locally for form UX,
 * actual submission delegated to `onSubmit` callback.
 */
export function TimesheetEntryForm({
  projects,
  weekStart,
  weekEnd,
  isDisabled,
  isSubmitting,
  onSubmit,
}: TimesheetEntryFormProps) {
  const [projectId, setProjectId] = useState<number | "">("");
  const [workDate, setWorkDate] = useState(weekStart);
  const [minutes, setMinutes] = useState("60");
  const [description, setDescription] = useState("");

  const defaultProjectId = projects.length > 0 ? projects[0].id : "";
  const effectiveProjectId = projectId === "" ? defaultProjectId : projectId;

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (effectiveProjectId === "" || isDisabled) return;
    onSubmit({
      project_id: effectiveProjectId,
      work_date: workDate,
      minutes: Number(minutes),
      description: description.length > 0 ? description : undefined,
    });
    setDescription("");
    setMinutes("60");
  };

  return (
    <DnaSection
      title="Log time"
      actions={
        projects.length === 0 ? (
          <Typography
            component={Link}
            to="/admin/projects"
            variant="body2"
            color="primary"
            sx={{ textDecoration: "none" }}
          >
            Add a project first
          </Typography>
        ) : undefined
      }
    >
      <Box
        component="form"
        onSubmit={handleSubmit}
        data-testid="timesheet-entry-form"
        sx={{
          display: "grid",
          gridTemplateColumns: { xs: "1fr", md: "1fr 1fr 1fr 1fr" },
          gap: 2,
        }}
      >
        <DnaFormField label="Project">
          <DnaSelect
            value={effectiveProjectId}
            onChange={(e) => setProjectId(e.target.value as number)}
            disabled={projects.length === 0 || isDisabled}
            data-testid="timesheet-entry-project"
          >
            {projects.length === 0 ? (
              <MenuItem value="">No projects</MenuItem>
            ) : (
              projects.map((p) => (
                <MenuItem key={p.id} value={p.id}>
                  {p.name}
                </MenuItem>
              ))
            )}
          </DnaSelect>
        </DnaFormField>

        <DnaFormField label="Work date">
          <DnaTextField
            type="date"
            value={workDate}
            onChange={(e) => setWorkDate(e.target.value)}
            slotProps={{
              input: { inputProps: { min: weekStart, max: weekEnd } },
            }}
            disabled={isDisabled}
            data-testid="timesheet-entry-date"
          />
        </DnaFormField>

        <DnaFormField label="Minutes">
          <DnaTextField
            type="number"
            value={minutes}
            onChange={(e) => setMinutes(e.target.value)}
            slotProps={{ input: { inputProps: { min: 1, max: 1440 } } }}
            disabled={isDisabled}
            data-testid="timesheet-entry-minutes"
          />
        </DnaFormField>

        <DnaFormField label="Description">
          <DnaTextField
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="What did you work on?"
            disabled={isDisabled}
            data-testid="timesheet-entry-description"
          />
        </DnaFormField>

        <Box sx={{ gridColumn: { md: "1 / -1" } }}>
          <DnaButton
            type="submit"
            size="small"
            disabled={isSubmitting || effectiveProjectId === "" || isDisabled}
            data-testid="timesheet-entry-submit"
          >
            {isSubmitting ? "Saving\u2026" : "Add entry"}
          </DnaButton>
        </Box>
      </Box>
    </DnaSection>
  );
}
