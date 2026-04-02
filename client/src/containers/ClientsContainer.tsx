import { useState } from "react";
import Box from "@mui/material/Box";
import { useClients, useCreateClient, useUpdateClient } from "../data";
import { ClientForm, ClientList } from "../components/clients";

type ClientDraft = { name: string; is_active: boolean };

/**
 * ClientsContainer – wires data layer to client components.
 */
export function ClientsContainer() {
  const { data: clients = [], isLoading } = useClients();
  const createClient = useCreateClient();
  const updateClient = useUpdateClient();
  const [drafts, setDrafts] = useState<Record<number, ClientDraft>>({});

  return (
    <Box
      sx={{ display: "flex", flexDirection: "column", gap: 3 }}
      data-testid="clients-page"
    >
      <ClientForm
        isSubmitting={createClient.isPending}
        onSubmit={(payload) => createClient.mutate(payload)}
      />
      <ClientList
        clients={clients}
        isLoading={isLoading}
        drafts={drafts}
        isSaving={updateClient.isPending}
        onDraftChange={(id, draft) =>
          setDrafts((prev) => ({ ...prev, [id]: draft }))
        }
        onSave={(id) => {
          const draft = drafts[id];
          if (!draft) return;
          updateClient.mutate({ id, name: draft.name, is_active: draft.is_active });
        }}
      />
    </Box>
  );
}
