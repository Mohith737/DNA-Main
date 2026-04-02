import { Link } from "react-router-dom";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { DnaPageHeader, DnaSection } from "../design-system";

const routes = [
  { path: "/", label: "Timesheet", description: "Log and manage weekly time entries" },
  { path: "/admin/clients", label: "Clients", description: "Manage client records" },
  { path: "/admin/projects", label: "Projects", description: "Manage project records" },
  { path: "/login", label: "Login", description: "Authentication page" },
  { path: "/logout", label: "Logout", description: "Sign out and clear session" },
  { path: "/showcase", label: "Showcase", description: "Design system component gallery" },
  { path: "/sitemap", label: "Sitemap", description: "This page — all application routes" },
];

/**
 * SitemapPage – project harness listing all application routes.
 *
 * Helps developers and testers quickly navigate to any page.
 */
export function SitemapPage() {
  return (
    <>
      <DnaPageHeader
        title="Sitemap"
        subtitle="All application routes at a glance"
      />
      <DnaSection title="Routes">
        <Stack spacing={1.5}>
          {routes.map((route) => (
            <Stack
              key={route.path}
              direction="row"
              spacing={2}
              alignItems="baseline"
            >
              <Typography
                component={Link}
                to={route.path}
                variant="body2"
                fontWeight={600}
                color="primary"
                sx={{ textDecoration: "none", minWidth: 160 }}
              >
                {route.path}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {route.label} — {route.description}
              </Typography>
            </Stack>
          ))}
        </Stack>
      </DnaSection>
    </>
  );
}
