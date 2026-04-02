import Box from "@mui/material/Box";
import { type FormEvent, useState } from "react";
import { DnaButton, DnaTextField, DnaCheckbox, DnaSection } from "../../design-system";

type ClientFormProps = {
  isSubmitting: boolean;
  onSubmit: (payload: { name: string; is_active: boolean }) => void;
};

/**
 * Form for creating a new client.
 */
export function ClientForm({ isSubmitting, onSubmit }: ClientFormProps) {
  const [name, setName] = useState("");
  const [isActive, setIsActive] = useState(true);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    onSubmit({ name: name.trim(), is_active: isActive });
    setName("");
    setIsActive(true);
  };

  return (
    <DnaSection title="Create client">
      <Box
        component="form"
        onSubmit={handleSubmit}
        data-testid="client-create-form"
        sx={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: 2 }}
      >
        <DnaTextField
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Client name"
          data-testid="client-create-name"
        />
        <DnaCheckbox
          label="Active"
          checked={isActive}
          onChange={(e) => setIsActive((e.target as HTMLInputElement).checked)}
          data-testid="client-create-active"
        />
        <DnaButton
          type="submit"
          size="small"
          disabled={isSubmitting}
          data-testid="client-create-submit"
        >
          {isSubmitting ? "Saving\u2026" : "Add client"}
        </DnaButton>
      </Box>
    </DnaSection>
  );
}
