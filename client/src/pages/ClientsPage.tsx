import { DnaPageHeader } from "../design-system";
import { ClientsContainer } from "../containers/ClientsContainer";

/**
 * ClientsPage – thin route handler.
 */
export function ClientsPage() {
  return (
    <>
      <DnaPageHeader title="Clients" />
      <ClientsContainer />
    </>
  );
}
