import { test, expect } from "@playwright/test";
import { TimesheetPageObject } from "./pages/TimesheetPageObject";

/**
 * End-to-end tests for the Timesheet feature.
 *
 * Prerequisites:
 *   - Backend running on :8000 with ALLOW_IMPERSONATE=true and seed data
 *   - Frontend dev server running on :5173
 *
 * Each test run uses a unique user created by the Playwright global setup
 * which then impersonates that user via the admin API.
 *
 * Run: npm run test:e2e
 */

test.describe("Timesheet flow", () => {
  let timesheetPage: TimesheetPageObject;

  test.beforeEach(async ({ page }) => {
    timesheetPage = new TimesheetPageObject(page);
  });

  test("1 — Login and see the timesheet page", async ({ page }) => {
    // Navigate to root — should land on the timesheet page
    await page.goto("/");

    // Should land on the timesheet page
    await timesheetPage.expectLoaded();
    await timesheetPage.expectStatus("Draft");

    // User info should be visible in the shell
    await expect(page.getByTestId("auth-user-name")).toBeVisible();
  });

  test("2 — Create a timesheet entry", async ({ page }) => {
    // Already authenticated via global setup
    await page.goto("/");
    await timesheetPage.expectLoaded();

    // Add an entry
    await timesheetPage.addEntry("120", "E2E test entry");

    // Wait for the entry to appear
    await expect(page.getByText("E2E test entry")).toBeVisible({ timeout: 10_000 });
  });

  test("3 — Edit a timesheet entry", async ({ page }) => {
    // Already authenticated via global setup
    await page.goto("/");
    await timesheetPage.expectLoaded();

    // Create an entry to edit
    await timesheetPage.addEntry("60", "Entry to edit");
    await expect(page.getByText("Entry to edit")).toBeVisible({ timeout: 10_000 });

    // Find the last edit button (icon button with EditIcon)
    const editButtons = page
      .locator(
        '[data-testid^="timesheet-entry-edit-"]:not([data-testid*="minutes"]):not([data-testid*="description"])',
      )
      .filter({ has: page.locator("svg") });
    const lastEditButton = editButtons.last();
    await lastEditButton.click();

    // The edit minutes field should be visible - find the last one
    const editMinutesFields = page.locator(
      '[data-testid^="timesheet-entry-edit-minutes-"] input',
    );
    await editMinutesFields.last().fill("90");

    // Save
    const saveButtons = page.locator('[data-testid^="timesheet-entry-save-"]');
    await saveButtons.last().click();

    // Verify the updated value appears
    await expect(page.getByText("90 min")).toBeVisible({ timeout: 10_000 });
  });

  test("4 — Submit the week", async ({ page }) => {
    // Already authenticated via global setup
    await page.goto("/");
    await timesheetPage.expectLoaded();

    // Submit the week
    await timesheetPage.submitWeek();

    // Status should change to Submitted
    await timesheetPage.expectStatus("Submitted");

    // Submit button should be disabled
    await expect(timesheetPage.submitWeekButton).toBeDisabled();
  });
});
