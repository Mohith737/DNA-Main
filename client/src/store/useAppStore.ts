import { create } from "zustand";

interface EditDraft {
  minutes: string;
  description: string;
}

interface AppState {
  /* ── Timesheet UI state ── */

  /** ID of the entry currently being edited, or null. */
  editingEntryId: number | null;
  /** Draft values for the entry being edited. */
  editDraft: EditDraft;

  /* ── Actions ── */

  /** Begin editing an entry – sets the draft from the entry's current values. */
  startEditing: (entryId: number, minutes: number, description: string) => void;
  /** Cancel editing – clears editing state. */
  cancelEditing: () => void;
  /** Update a single field in the edit draft. */
  updateEditDraft: (field: keyof EditDraft, value: string) => void;
}

const INITIAL_DRAFT: EditDraft = { minutes: "60", description: "" };

/**
 * Global application UI store (Zustand).
 *
 * Manages client-only state that doesn't belong to the server.
 * Server state (entries, weeks, projects) lives in React Query.
 */
export const useAppStore = create<AppState>((set) => ({
  editingEntryId: null,
  editDraft: INITIAL_DRAFT,

  startEditing: (entryId, minutes, description) =>
    set({
      editingEntryId: entryId,
      editDraft: { minutes: String(minutes), description: description ?? "" },
    }),

  cancelEditing: () =>
    set({ editingEntryId: null, editDraft: INITIAL_DRAFT }),

  updateEditDraft: (field, value) =>
    set((state) => ({
      editDraft: { ...state.editDraft, [field]: value },
    })),
}));
