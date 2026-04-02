import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import EditIcon from "@mui/icons-material/Edit";
import DeleteIcon from "@mui/icons-material/Delete";
import SaveIcon from "@mui/icons-material/Save";
import CloseIcon from "@mui/icons-material/Close";
import {
  DnaTextField,
  DnaIconButton,
  DnaTableRow,
  DnaTableCell,
} from "../../design-system";

type EditDraft = { minutes: string; description: string };

type TimesheetEntryRowProps = {
  entryId: number;
  projectName: string;
  workDate: string;
  minutes: number;
  description: string | null | undefined;
  /* editing state */
  isEditing: boolean;
  isSubmitted: boolean;
  editDraft: EditDraft;
  isSaving: boolean;
  /* callbacks */
  onEdit: () => void;
  onSave: () => void;
  onCancel: () => void;
  onDelete: () => void;
  onDraftChange: (field: keyof EditDraft, value: string) => void;
};

/**
 * A single row in the timesheet entries table.
 * Supports view mode and inline edit mode.
 */
export function TimesheetEntryRow({
  entryId,
  projectName,
  workDate,
  minutes,
  description,
  isEditing,
  isSubmitted,
  editDraft,
  isSaving,
  onEdit,
  onSave,
  onCancel,
  onDelete,
  onDraftChange,
}: TimesheetEntryRowProps) {
  if (isEditing) {
    return (
      <DnaTableRow data-testid={`timesheet-entry-${entryId}`}>
        <DnaTableCell>
          <Typography variant="body2" fontWeight={600}>
            {projectName}
          </Typography>
        </DnaTableCell>
        <DnaTableCell>{workDate}</DnaTableCell>
        <DnaTableCell>
          <DnaTextField
            type="number"
            value={editDraft.minutes}
            onChange={(e) => onDraftChange("minutes", e.target.value)}
            slotProps={{ input: { inputProps: { min: 1, max: 1440 } } }}
            sx={{ width: 100 }}
            data-testid={`timesheet-entry-edit-minutes-${entryId}`}
          />
        </DnaTableCell>
        <DnaTableCell>
          <DnaTextField
            value={editDraft.description}
            onChange={(e) => onDraftChange("description", e.target.value)}
            placeholder="Update description"
            fullWidth
            data-testid={`timesheet-entry-edit-description-${entryId}`}
          />
        </DnaTableCell>
        <DnaTableCell align="right">
          <Box sx={{ display: "flex", gap: 0.5, justifyContent: "flex-end" }}>
            <DnaIconButton
              color="primary"
              onClick={onSave}
              disabled={isSaving}
              data-testid={`timesheet-entry-save-${entryId}`}
            >
              <SaveIcon fontSize="small" />
            </DnaIconButton>
            <DnaIconButton
              onClick={onCancel}
              data-testid={`timesheet-entry-cancel-${entryId}`}
            >
              <CloseIcon fontSize="small" />
            </DnaIconButton>
          </Box>
        </DnaTableCell>
      </DnaTableRow>
    );
  }

  return (
    <DnaTableRow data-testid={`timesheet-entry-${entryId}`}>
      <DnaTableCell>
        <Typography variant="body2" fontWeight={600}>
          {projectName}
        </Typography>
      </DnaTableCell>
      <DnaTableCell>{workDate}</DnaTableCell>
      <DnaTableCell>{minutes} min</DnaTableCell>
      <DnaTableCell>
        <Typography variant="body2" color="text.secondary">
          {description || "No description"}
        </Typography>
      </DnaTableCell>
      <DnaTableCell align="right">
        <Box sx={{ display: "flex", gap: 0.5, justifyContent: "flex-end" }}>
          <DnaIconButton
            onClick={onEdit}
            disabled={isSubmitted}
            data-testid={`timesheet-entry-edit-${entryId}`}
          >
            <EditIcon fontSize="small" />
          </DnaIconButton>
          <DnaIconButton
            color="error"
            onClick={onDelete}
            disabled={isSubmitted}
            data-testid={`timesheet-entry-delete-${entryId}`}
          >
            <DeleteIcon fontSize="small" />
          </DnaIconButton>
        </Box>
      </DnaTableCell>
    </DnaTableRow>
  );
}
