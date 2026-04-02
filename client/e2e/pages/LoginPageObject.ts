import type { Page, Locator } from "@playwright/test";

/**
 * Page Object for the Login page.
 *
 * Encapsulates selectors and actions so tests read like plain English.
 *
 * Note: MUI TextField renders a wrapper `<div>` with the data-testid.
 * We chain `.locator('input')` to reach the actual input element.
 */
export class LoginPageObject {
  readonly page: Page;
  readonly emailInput: Locator;
  readonly passwordInput: Locator;
  readonly devLoginButton: Locator;
  readonly googleLoginButton: Locator;
  readonly loginPanel: Locator;
  readonly loginError: Locator;

  constructor(page: Page) {
    this.page = page;
    this.emailInput = page.getByTestId("login-email").locator("input");
    this.passwordInput = page.getByTestId("login-password").locator("input");
    this.devLoginButton = page.getByTestId("login-dev");
    this.googleLoginButton = page.getByTestId("login-google");
    this.loginPanel = page.getByTestId("login-panel");
    this.loginError = page.getByTestId("login-error");
  }

  /** Navigate to the login page. */
  async goto() {
    await this.page.goto("/login");
  }

  /** Perform a dev login with the given credentials. */
  async devLogin(email: string, password: string) {
    await this.emailInput.fill(email);
    await this.passwordInput.fill(password);
    await this.devLoginButton.click();
  }

  /** Assert that the login panel is visible. */
  async expectVisible() {
    await this.loginPanel.waitFor({ state: "visible" });
  }
}
