import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import RouteError from "@/app/error";

describe("RouteError", () => {
  it("offers a retry that calls the framework retry handler", () => {
    const retry = vi.fn();

    render(<RouteError error={new Error("boom")} retry={retry} />);
    fireEvent.click(screen.getByRole("button", { name: /try again/i }));

    expect(retry).toHaveBeenCalledOnce();
  });

  it("shows the server digest as a reference but never the error message", () => {
    const error = Object.assign(new Error("secret internal detail"), { digest: "digest-42" });

    render(<RouteError error={error} retry={() => undefined} />);

    expect(screen.getByText("Reference: digest-42")).toBeInTheDocument();
    expect(screen.queryByText(/secret internal detail/)).not.toBeInTheDocument();
  });

  it("copes with thrown values that are not errors", () => {
    render(<RouteError error="plain string" retry={() => undefined} />);

    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.queryByText(/Reference:/)).not.toBeInTheDocument();
  });
});
