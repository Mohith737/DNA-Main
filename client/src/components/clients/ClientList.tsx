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
import type { Client } from "../../lib/api";

type ClientDraft = { name: string; is_active: boolean };

type ClientListProps = {
  clients: Client[];
  isLoading: boolean;
  drafts: Record<number, ClientDraft>;
  isSaving: boolean;
  onDraftChange: (clientId: number, draft: ClientDraft) => void;
  onSave: (clientId: number) => void;
};

const COLUMNS = [
  { key: "name", label: "Name" },
  { key: "active", label: "Active", width: 100 },
  { key: "actions", label: "", width: 80, align: "right" as const },
];

/**
 * Renders the list of clients with inline editing.
 */
export function ClientList({
  clients,
  isLoading,
  drafts,
  isSaving,
  onDraftChange,
  onSave,
}: ClientListProps) {
  return (
    <DnaSection title="Clients">
      {isLoading ? (
        <>
          <DnaSkeleton height={40} sx={{ mb: 1 }} />
          <DnaSkeleton height={40} sx={{ mb: 1 }} />
          <DnaSkeleton height={40} />
        </>
      ) : clients.length === 0 ? (
        <Typography variant="body2" color="text.secondary">
          No clients yet.
        </Typography>
      ) : (
        <DnaTable columns={COLUMNS} data-testid="clients-table">
          {clients.map((client) => {
            const draft = drafts[client.id] ?? client;
            return (
              <DnaTableRow
                key={client.id}
                data-testid={`client-row-${client.id}`}
              >
                <DnaTableCell>
                  <DnaTextField
                    value={draft.name}
                    onChange={(e) =>
                      onDraftChange(client.id, {
                        ...draft,
                        name: e.target.value,
                      })
                    }
                    fullWidth
                    data-testid={`client-name-input-${client.id}`}
                  />
                </DnaTableCell>
                <DnaTableCell>
                  <DnaCheckbox
                    label="Active"
                    checked={draft.is_active}
                    onChange={(e) =>
                      onDraftChange(client.id, {
                        ...draft,
                        is_active: (e.target as HTMLInputElement).checked,
                      })
                    }
                    data-testid={`client-active-toggle-${client.id}`}
                  />
                </DnaTableCell>
                <DnaTableCell align="right">
                  <DnaButton
                    size="small"
                    variant="outlined"
                    color="inherit"
                    onClick={() => onSave(client.id)}
                    disabled={isSaving}
                    data-testid={`client-save-${client.id}`}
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
