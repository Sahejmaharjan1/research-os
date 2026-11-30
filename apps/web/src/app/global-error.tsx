"use client";

type GlobalErrorProps = {
  error: unknown;
  retry: () => void;
};

export default function GlobalError({ retry }: GlobalErrorProps) {
  return (
    <html lang="en">
      <body
        style={{
          margin: 0,
          minHeight: "100svh",
          display: "grid",
          placeItems: "center",
          fontFamily: "ui-sans-serif, system-ui, sans-serif",
          background: "#faf9f6",
          color: "#1c2033",
        }}
      >
        <main role="alert" style={{ maxWidth: "26rem", padding: "2rem", textAlign: "center" }}>
          <h1 style={{ fontFamily: "ui-serif, Georgia, serif", fontSize: "1.5rem" }}>
            ResearchOS is unavailable
          </h1>
          <p style={{ lineHeight: 1.6 }}>
            An unexpected error stopped the application from rendering.
          </p>
          <button
            type="button"
            onClick={() => retry()}
            style={{
              padding: "0.5rem 1rem",
              borderRadius: "0.5rem",
              border: "1px solid #1c2033",
              background: "#1c2033",
              color: "#faf9f6",
              cursor: "pointer",
            }}
          >
            Try again
          </button>
        </main>
      </body>
    </html>
  );
}
