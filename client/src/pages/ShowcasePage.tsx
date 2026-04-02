import Box from "@mui/material/Box";
import Divider from "@mui/material/Divider";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import {
  DnaButton,
  DnaTextField,
  DnaSelect,
  DnaChip,
  DnaIconButton,
  DnaCheckbox,
  DnaAlert,
  DnaSkeleton,
  DnaFormField,
  DnaStatusBadge,
  DnaTable,
  DnaTableRow,
  DnaTableCell,
  DnaCard,
  DnaPageHeader,
  DnaSection,
} from "../design-system";
import EditIcon from "@mui/icons-material/Edit";
import DeleteIcon from "@mui/icons-material/Delete";

/**
 * ShowcasePage – project harness that renders every design system
 * component with mock data.
 *
 * Use this page to visually verify the design system and for
 * Playwright screenshot tests.
 */
export function ShowcasePage() {
  return (
    <>
      <DnaPageHeader
        title="Design System Showcase"
        subtitle="All DNA design system components rendered with mock data"
      />

      <Stack spacing={3}>
        {/* ── Atoms ── */}
        <DnaSection title="Atoms — Buttons">
          <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
            <DnaButton>Primary (default)</DnaButton>
            <DnaButton variant="outlined">Outlined</DnaButton>
            <DnaButton color="primary">Primary Color</DnaButton>
            <DnaButton color="error">Error</DnaButton>
            <DnaButton disabled>Disabled</DnaButton>
            <DnaButton size="small">Small</DnaButton>
            <DnaIconButton color="primary">
              <EditIcon fontSize="small" />
            </DnaIconButton>
            <DnaIconButton color="error">
              <DeleteIcon fontSize="small" />
            </DnaIconButton>
          </Stack>
        </DnaSection>

        <DnaSection title="Atoms — Inputs">
          <Stack direction="row" spacing={2} flexWrap="wrap" useFlexGap>
            <DnaTextField placeholder="Text input" />
            <DnaTextField type="number" placeholder="Number" sx={{ width: 120 }} />
            <DnaTextField type="date" defaultValue="2026-02-09" />
            <DnaSelect inputLabel="Project" value="1">
              <MenuItem value="1">Alpha Project</MenuItem>
              <MenuItem value="2">Beta Project</MenuItem>
            </DnaSelect>
            <DnaCheckbox label="Active" defaultChecked />
          </Stack>
        </DnaSection>

        <DnaSection title="Atoms — Feedback">
          <Stack spacing={1}>
            <DnaAlert severity="success">Operation completed successfully.</DnaAlert>
            <DnaAlert severity="error">Something went wrong.</DnaAlert>
            <DnaAlert severity="warning">Proceed with caution.</DnaAlert>
            <DnaAlert severity="info">Here is some information.</DnaAlert>
          </Stack>
        </DnaSection>

        <DnaSection title="Atoms — Chips & Skeletons">
          <Stack direction="row" spacing={1} alignItems="center" flexWrap="wrap" useFlexGap>
            <DnaChip label="Default" />
            <DnaChip label="Primary" color="primary" />
            <DnaChip label="Success" color="success" />
            <DnaChip label="Warning" color="warning" />
            <DnaChip label="Error" color="error" />
          </Stack>
          <Box sx={{ mt: 2 }}>
            <DnaSkeleton width="60%" height={24} sx={{ mb: 1 }} />
            <DnaSkeleton width="40%" height={24} />
          </Box>
        </DnaSection>

        <Divider />

        {/* ── Molecules ── */}
        <DnaSection title="Molecules — FormField & StatusBadge">
          <Stack direction="row" spacing={3} flexWrap="wrap" useFlexGap>
            <DnaFormField label="Project Name">
              <DnaTextField placeholder="Enter project name" />
            </DnaFormField>
            <DnaFormField label="Hours">
              <DnaTextField type="number" placeholder="0" sx={{ width: 100 }} />
            </DnaFormField>
          </Stack>
          <Stack direction="row" spacing={1} sx={{ mt: 2 }}>
            <DnaStatusBadge status="draft" />
            <DnaStatusBadge status="submitted" />
            <DnaStatusBadge status="approved" />
            <DnaStatusBadge status="rejected" />
            <DnaStatusBadge status="active" />
            <DnaStatusBadge status="inactive" />
            <DnaStatusBadge status="unknown" />
          </Stack>
        </DnaSection>

        <Divider />

        {/* ── Organisms ── */}
        <DnaSection title="Organisms — Table">
          <DnaTable
            columns={[
              { key: "project", label: "Project" },
              { key: "date", label: "Date", width: "20%" },
              { key: "hours", label: "Hours", width: "15%" },
              { key: "status", label: "Status", width: "15%" },
            ]}
          >
            <DnaTableRow>
              <DnaTableCell>
                <Typography variant="body2" fontWeight={600}>
                  Alpha Project
                </Typography>
              </DnaTableCell>
              <DnaTableCell>2026-02-09</DnaTableCell>
              <DnaTableCell>4h</DnaTableCell>
              <DnaTableCell>
                <DnaStatusBadge status="submitted" />
              </DnaTableCell>
            </DnaTableRow>
            <DnaTableRow>
              <DnaTableCell>
                <Typography variant="body2" fontWeight={600}>
                  Beta Project
                </Typography>
              </DnaTableCell>
              <DnaTableCell>2026-02-09</DnaTableCell>
              <DnaTableCell>2h</DnaTableCell>
              <DnaTableCell>
                <DnaStatusBadge status="draft" />
              </DnaTableCell>
            </DnaTableRow>
          </DnaTable>
        </DnaSection>

        <DnaSection title="Organisms — Card">
          <DnaCard sx={{ bgcolor: "grey.50" }}>
            <Typography variant="body2">
              This is a DnaCard rendered inside a DnaSection. Cards are used for
              content grouping without a title bar.
            </Typography>
          </DnaCard>
        </DnaSection>

        <Divider />

        {/* ── Layout ── */}
        <DnaSection title="Layout — PageHeader">
          <DnaCard sx={{ bgcolor: "grey.50" }}>
            <DnaPageHeader
              title="Sample Page"
              subtitle="This is what a page header looks like"
              actions={<DnaButton size="small">Action</DnaButton>}
            />
          </DnaCard>
        </DnaSection>
      </Stack>
    </>
  );
}
