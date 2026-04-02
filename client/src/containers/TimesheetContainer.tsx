import { useMemo } from "react";
import Box from "@mui/material/Box";
import {
  useTimesheetEntries,
  useTimesheetWeeks,
  useProjects,
  useCreateEntry,
  useUpdateEntry,
  useDeleteEntry,
  useSubmitWeek,
} from "../data";
import { useAppStore } from "../store/useAppStore";
import { addDays, formatRange, startOfWeek, toDateInputValue } from "../lib/date";
import {
  TimesheetWeekHeader,
  TimesheetEntryForm,
  TimesheetEntryList,
} from "../components/timesheet";

/**
 * TimesheetContainer – wires React Query data, Zustand UI state,
 * and mutations to the stateless timesheet components.
 */
export function TimesheetContainer() {
  /* ── Week dates ── */
  const weekStart = useMemo(() => startOfWeek(new Date()), []);
  const weekEnd = useMemo(() => addDays(weekStart, 6), [weekStart]);
  const weekStartStr = toDateInputValue(weekStart);
  const weekEndStr = toDateInputValue(weekEnd);
  const weekLabel = formatRange(weekStart, weekEnd);

  /* ── Queries ── */
  const { data: entries = [], isLoading: entriesLoading } = useTimesheetEntries(
    weekStartStr,
    weekEndStr,
  );
  const { data: weeks = [] } = useTimesheetWeeks(weekStartStr);
  const { data: projects = [] } = useProjects();

  /* ── Derived state ── */
  const currentWeek = weeks[0];
  const status = currentWeek?.status ?? "draft";
  const isSubmitted = status === "submitted";
  const totalMinutes = entries.reduce((sum, e) => sum + e.minutes, 0);

  /* ── Mutations ── */
  const createEntry = useCreateEntry(weekStartStr);
  const updateEntry = useUpdateEntry(weekStartStr);
  const deleteEntry = useDeleteEntry(weekStartStr);
  const submitWeek = useSubmitWeek(weekStartStr);

  /* ── Zustand store (UI editing state) ── */
  const {
    editingEntryId,
    editDraft,
    startEditing,
    cancelEditing,
    updateEditDraft,
  } = useAppStore();

  /* ── Handlers ── */
  const handleSaveEdit = () => {
    if (editingEntryId == null) return;
    updateEntry.mutate(
      {
        id: editingEntryId,
        minutes: Number(editDraft.minutes),
        description:
          editDraft.description.length > 0 ? editDraft.description : undefined,
      },
      { onSuccess: cancelEditing },
    );
  };

  return (
    <Box
      sx={{ display: "flex", flexDirection: "column", gap: 3 }}
      data-testid="timesheet-page"
    >
      <TimesheetWeekHeader
        weekLabel={weekLabel}
        status={status}
        totalMinutes={totalMinutes}
        isSubmitting={submitWeek.isPending}
        onSubmit={() => submitWeek.mutate()}
      />

      <TimesheetEntryForm
        projects={projects}
        weekStart={weekStartStr}
        weekEnd={weekEndStr}
        isDisabled={isSubmitted}
        isSubmitting={createEntry.isPending}
        onSubmit={(payload) => createEntry.mutate(payload)}
      />

      <TimesheetEntryList
        entries={entries}
        projects={projects}
        isLoading={entriesLoading}
        isSubmitted={isSubmitted}
        editingEntryId={editingEntryId}
        editDraft={editDraft}
        isSaving={updateEntry.isPending}
        onEdit={(entry) =>
          startEditing(entry.id, entry.minutes, entry.description ?? "")
        }
        onSave={handleSaveEdit}
        onCancel={cancelEditing}
        onDelete={(id) => deleteEntry.mutate(id)}
        onDraftChange={updateEditDraft}
      />
    </Box>
  );
}
