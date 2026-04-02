import { DnaPageHeader } from "../design-system";
import { ProjectsContainer } from "../containers/ProjectsContainer";

/**
 * ProjectsPage – thin route handler.
 */
export function ProjectsPage() {
  return (
    <>
      <DnaPageHeader title="Projects" />
      <ProjectsContainer />
    </>
  );
}
