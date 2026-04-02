import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";

type DnaFormFieldProps = {
  /** Label displayed above the input. */
  label: string;
  /** The input control (DnaTextField, DnaSelect, etc.). */
  children: ReactNode;
};

/**
 * DnaFormField – label + input combo.
 *
 * Renders a consistent uppercase label above any form control.
 * Use this instead of ad-hoc label markup to keep forms uniform.
 */
export function DnaFormField({ label, children }: DnaFormFieldProps) {
  return (
    <Box sx={{ display: "flex", flexDirection: "column", gap: 0.5 }}>
      <Typography variant="subtitle2" color="text.secondary">
        {label}
      </Typography>
      {children}
    </Box>
  );
}
