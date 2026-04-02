import { describe, it, expect, beforeEach, vi } from "vitest";
import { writeCsrfToken } from "../api";

describe("api() fetch wrapper", () => {
  beforeEach(() => {
    sessionStorage.clear();
    vi.restoreAllMocks();
  });

  it("sends GET without CSRF header", async () => {
    const { api } = await import("../api");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ data: "ok" }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await api("/api/v1/test");

    const [, options] = mockFetch.mock.calls[0];
    expect(options.method).toBe("GET");
    const headers = options.headers as Headers;
    expect(headers.has("X-CSRF-Token")).toBe(false);
  });

  it("sends POST with CSRF header when token is set", async () => {
    writeCsrfToken("my-csrf");
    // Re-import to pick up the new sessionStorage state
    const { api } = await import("../api");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: () => Promise.resolve({ id: 1 }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await api("/api/v1/test", { body: "{}" }, "POST");

    const [, options] = mockFetch.mock.calls[0];
    expect(options.method).toBe("POST");
    const headers = options.headers as Headers;
    expect(headers.get("X-CSRF-Token")).toBe("my-csrf");
    expect(headers.get("Content-Type")).toBe("application/json");
  });

  it("throws on non-OK response", async () => {
    const { api } = await import("../api");
    const mockFetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 401,
      statusText: "Unauthorized",
      text: () => Promise.resolve("Not authorized"),
    });
    vi.stubGlobal("fetch", mockFetch);

    await expect(api("/api/v1/test")).rejects.toThrow("Not authorized");
  });
});
