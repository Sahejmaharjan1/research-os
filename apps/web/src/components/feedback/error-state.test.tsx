import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ErrorState } from "@/components/feedback/error-state";

describe("ErrorState", () => {
  it("announces the problem as an alert", () => {
    render(<ErrorState title="Could not load" description="Try again later." />);

    const alert = screen.getByRole("alert");
    expect(alert).toHaveTextContent("Could not load");
    expect(alert).toHaveTextContent("Try again later.");
  });

  it("shows the reference only when provided", () => {
    const { rerender } = render(<ErrorState title="t" description="d" />);
    expect(screen.queryByText(/Reference:/)).not.toBeInTheDocument();

    rerender(<ErrorState title="t" description="d" reference="abc123" />);
    expect(screen.getByText("Reference: abc123")).toBeInTheDocument();
  });

  it("renders an action that can be activated", () => {
    const onRetry = vi.fn();
    render(
      <ErrorState title="t" description="d" action={<button onClick={onRetry}>Retry</button>} />,
    );

    fireEvent.click(screen.getByRole("button", { name: "Retry" }));

    expect(onRetry).toHaveBeenCalledOnce();
  });
});
