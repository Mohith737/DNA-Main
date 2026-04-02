import Box from "@mui/material/Box";
import MenuItem from "@mui/material/MenuItem";
import { type FormEvent, useState } from "react";
import {
  DnaButton,
  DnaTextField,
  DnaSelect,
  DnaCheckbox,
  DnaSection,
  DnaFormField,
} from "../../design-system";
import type { Client } from "../../lib/api";

type ProjectFormProps = {
  clients: Client[];
  isSubmitting: boolean;
  onSubmit: (payload: {
    client_id: number;
    name: string;
    is_active: boolean;
  }) => void;
};

/**
 * Form for creating a new project.
 */
export function ProjectForm({
  clients,
  isSubmitting,
  onSubmit,
}: ProjectFormProps) {
  const [clientId, setClientId] = useState<number | "">("");
  const [name, setName] = useState("");
  const [isActive, setIsActive] = useState(true);

  const defaultClientId = clients.length > 0 ? clients[0].id : "";
  const effectiveClientId = clientId === "" ? defaultClientId : clientId;

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (effectiveClientId === "" || !name.trim()) return;
    onSubmit({
      client_id: effectiveClientId,
      name: name.trim(),
      is_active: isActive,
    });
    setName("");
    setIsActive(true);
  };

  return (
    <DnaSection title="Create project">
      <Box
        component="form"
        onSubmit={handleSubmit}
        data-testid="project-create-form"
        sx={{ display: "flex", flexWrap: "wrap", alignItems: "flex-end", gap: 2 }}
      >
        <DnaFormField label="Client">
          <DnaSelect
            value={effectiveClientId}
            onChange={(e) => setClientId(e.target.value as number)}
            data-testid="project-create-client"
          >
            {clients.length === 0 ? (
              <MenuItem value="">No clients</MenuItem>
            ) : (
              clients.map((c) => (
                <MenuItem key={c.id} value={c.id}>
                  {c.name}
                </MenuItem>
              ))
            )}
          </DnaSelect>
        </DnaFormField>

        <DnaFormField label="Name">
          <DnaTextField
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Project name"
            data-testid="project-create-name"
          />
        </DnaFormField>

        <DnaCheckbox
          label="Active"
          checked={isActive}
          onChange={(e) => setIsActive((e.target as HTMLInputElement).checked)}
          data-testid="project-create-active"
        />

        <DnaButton
          type="submit"
          size="small"
          disabled={isSubmitting}
          data-testid="project-create-submit"
        >
          {isSubmitting ? "Saving\u2026" : "Add project"}
        </DnaButton>
      </Box>
    </DnaSection>
  );
}
