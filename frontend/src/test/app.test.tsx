import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { formatCompactCurrency, formatCurrency, formatDate } from "@/lib/utils";
import { Badge, Button, EmptyState } from "@/components/ui/primitives";
import LandingPage from "@/app/page";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/",
  useSearchParams: () => new URLSearchParams(),
}));

describe("Utility formatters", () => {
  it("formats standard USD currency cleanly", () => {
    expect(formatCurrency(1234.5, "USD")).toBe("$1,234.50");
    expect(formatCurrency(0, "USD")).toBe("$0.00");
  });

  it("formats compact currency for large values", () => {
    expect(formatCompactCurrency(25000, "USD")).toContain("25K");
  });

  it("formats ISO dates cleanly", () => {
    expect(formatDate("2026-12-01")).toContain("2026");
  });
});

describe("UI Components & Landing Page", () => {
  it("renders UI primitives correctly", () => {
    render(
      <div>
        <Button>Save Changes</Button>
        <Badge variant="success">On Track</Badge>
        <EmptyState
          icon={<span>Icon</span>}
          title="No data"
          description="Add records to begin."
        />
      </div>
    );
    expect(screen.getByText("Save Changes")).toBeInTheDocument();
    expect(screen.getByText("On Track")).toBeInTheDocument();
    expect(screen.getByText("No data")).toBeInTheDocument();
  });

  it("renders FinTrack AI landing page hero and demo launcher", () => {
    render(<LandingPage />);
    expect(screen.getByText(/Clarity over every dollar/i)).toBeInTheDocument();
    expect(screen.getByText(/Launch Interactive Demo/i)).toBeInTheDocument();
    expect(screen.getByText(/Complete Personal Finance Intelligence/i)).toBeInTheDocument();
  });
});
