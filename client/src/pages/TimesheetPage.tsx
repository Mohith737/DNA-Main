import { DnaPageHeader } from "../design-system";
import { TimesheetContainer } from "../containers/TimesheetContainer";

/**
 * TimesheetPage – thin route handler.
 * Delegates all logic to TimesheetContainer.
 */
export function TimesheetPage() {
  return (
    <>
      <DnaPageHeader title="Timesheet" />
      <TimesheetContainer />
    </>
  );
}
