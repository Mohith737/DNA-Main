import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { DnaCard } from "../organisms/DnaCard";
import type { ReactNode } from "react";

type DnaSectionProps = {
  /** Section heading. */
  title: string;
  /** Optional action area rendered in the header row. */
  actions?: ReactNode;
  /** Section content. */
  children: ReactNode;
  "data-testid"?: string;
};

/**
 * DnaSection – titled content section inside a card.
 *
 * Combines DnaCard with a title row. Use for logical groupings on a page
 * (e.g. "Log time", "Entries", "Create client").
 */
export function DnaSection({ title, actions, children, ...rest }: DnaSectionProps) {
  return (
    <DnaCard {...rest}>
      <Box
        sx={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: 2,
          mb: 2,
        }}
      >
        <Typography variant="h6" color="text.primary">
          {title}
        </Typography>
        {actions}
      </Box>
      {children}
    </DnaCard>
  );
}
