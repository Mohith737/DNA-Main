import type { Page, Locator } from "@playwright/test";
import { expect } from "@playwright/test";

/**
 * Page Object for the Timesheet page.
 *
 * Provides high-level methods for interacting with the timesheet:
 * adding entries, editing, deleting, and submitting the week.
 *
 * Note: MUI TextField/Select render a wrapper `<div>` with the data-testid.
 * We chain `.locator('input')` to reach the actual input element for fill().
 */
export class TimesheetPageObject {
  readonly page: Page;
  readonly container: Locator;
  readonly statusBadge: Locator;
  readonly submitWeekButton: Locator;
  readonly summary: Locator;
  readonly entryForm: Locator;
  readonly entryList: Locator;

  /* Form fields — drill into the inner <input> for MUI TextFields */
  readonly projectSelect: Locator;
  readonly dateInput: Locator;
  readonly minutesInput: Locator;
  readonly descriptionInput: Locator;
  readonly addEntryButton: Locator;

  constructor(page: Page) {
    this.page = page;
    this.container = page.getByTestId("timesheet-page");
    this.statusBadge = page.getByTestId("timesheet-status");
    this.submitWeekButton = page.getByTestId("timesheet-submit-week");
    this.summary = page.getByTestId("timesheet-summary");
    this.entryForm = page.getByTestId("timesheet-entry-form");
    this.entryList = page.getByTestId("timesheet-entry-list");

    this.projectSelect = page.getByTestId("timesheet-entry-project");
    this.dateInput = page.getByTestId("timesheet-entry-date").locator("input");
    this.minutesInput = page.getByTestId("timesheet-entry-minutes").locator("input");
    this.descriptionInput = page.getByTestId("timesheet-entry-description").locator("input");
    this.addEntryButton = page.getByTestId("timesheet-entry-submit");
  }

  /** Navigate to the timesheet page (root). */
  async goto() {
    await this.page.goto("/");
  }

  /** Wait for the timesheet page to be fully loaded. */
  async expectLoaded() {
    await this.container.waitFor({ state: "visible" });
  }

  /** Assert the week status badge text. */
  async expectStatus(status: "Draft" | "Submitted") {
    await expect(this.statusBadge).toHaveText(status);
  }

  /** Add a new timesheet entry via the form. */
  async addEntry(minutes: string, description: string) {
    await this.minutesInput.fill(minutes);
    await this.descriptionInput.fill(description);
    await this.addEntryButton.click();
  }

  /** Click edit on an entry, change minutes, save. */
  async editEntry(entryId: number, newMinutes: string) {
    await this.page
      .getByTestId(`timesheet-entry-edit-${entryId}`)
      .click();
    await this.page
      .getByTestId(`timesheet-entry-edit-minutes-${entryId}`)
      .locator("input")
      .fill(newMinutes);
    await this.page
      .getByTestId(`timesheet-entry-save-${entryId}`)
      .click();
  }

  /** Delete an entry by ID. */
  async deleteEntry(entryId: number) {
    await this.page
      .getByTestId(`timesheet-entry-delete-${entryId}`)
      .click();
  }

  /** Submit the current week. */
  async submitWeek() {
    await this.submitWeekButton.click();
  }

  /** Assert that the summary contains the expected total. */
  async expectTotalMinutes(expected: string) {
    await expect(this.summary).toContainText(expected);
  }
}
