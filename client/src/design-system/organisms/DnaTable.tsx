import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import type { ReactNode } from "react";

type DnaTableColumn = {
  /** Unique key. */
  key: string;
  /** Header label. */
  label: string;
  /** Column width (CSS value). */
  width?: string | number;
  /** Text alignment. Defaults to "left". */
  align?: "left" | "center" | "right";
};

type DnaTableProps = {
  /** Column definitions for the header. */
  columns: DnaTableColumn[];
  /** Table body rows – pass `<TableRow>` children. */
  children: ReactNode;
  /** data-testid for the table. */
  "data-testid"?: string;
};

/**
 * DnaTable – standard data table.
 *
 * Renders a consistent header from `columns` and slots body `children`.
 * Children should be MUI `<TableRow>` / `<TableCell>` elements.
 */
export function DnaTable({ columns, children, ...rest }: DnaTableProps) {
  return (
    <TableContainer {...rest}>
      <Table size="small">
        <TableHead>
          <TableRow>
            {columns.map((col) => (
              <TableCell
                key={col.key}
                align={col.align ?? "left"}
                sx={{ width: col.width }}
              >
                {col.label}
              </TableCell>
            ))}
          </TableRow>
        </TableHead>
        <TableBody>{children}</TableBody>
      </Table>
    </TableContainer>
  );
}

/* Re-export MUI cell/row for convenience so consumers don't need separate imports */
export { TableRow as DnaTableRow, TableCell as DnaTableCell };
