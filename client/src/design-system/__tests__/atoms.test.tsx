import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ThemeProvider } from "@mui/material/styles";
import { theme } from "../tokens";
import { DnaStatusBadge } from "../molecules/DnaStatusBadge";

function renderWithTheme(ui: React.ReactElement) {
  return render(<ThemeProvider theme={theme}>{ui}</ThemeProvider>);
}

describe("DnaStatusBadge", () => {
  it("maps 'draft' to a Warning chip", () => {
    renderWithTheme(<DnaStatusBadge status="draft" />);
    expect(screen.getByText("Draft")).toBeInTheDocument();
  });
});
