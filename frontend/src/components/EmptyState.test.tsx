/** @vitest-environment jsdom */
import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { EmptyState } from "./EmptyState";

describe("EmptyState", () => {
  it("renders a semantic heading and explanatory copy", () => {
    render(<EmptyState title="No approved records" description="Connect an approved source to continue." />);
    expect(screen.getByRole("heading", { name: "No approved records" })).toBeTruthy();
    expect(screen.getByText("Connect an approved source to continue.")).toBeTruthy();
  });
});
