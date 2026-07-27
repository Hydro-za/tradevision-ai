import { describe, it, expect, beforeEach, afterEach, vi } from "vitest";
import axios from "axios";
import MockAdapter from "axios-mock-adapter";
import { api, extractErrorMessage } from "../api";

// The interceptor uses the raw `axios` module directly for the refresh call
// (to avoid re-triggering its own interceptor), and the shared `api`
// instance for everything else — so we mock both independently.
const apiMock = new MockAdapter(api);
const rawAxiosMock = new MockAdapter(axios);

const originalLocation = window.location;

beforeEach(() => {
  localStorage.clear();
  apiMock.reset();
  rawAxiosMock.reset();
  // @ts-expect-error - overriding for test control of redirects
  delete window.location;
  // @ts-expect-error - minimal stub
  window.location = { ...originalLocation, href: "", pathname: "/dashboard" };
});

afterEach(() => {
  // @ts-expect-error - restoring the real Location object after overriding it for tests
  window.location = originalLocation;
});

describe("api client", () => {
  it("attaches the stored access token to outgoing requests", async () => {
    localStorage.setItem("tv_access_token", "my-access-token");
    apiMock.onGet("/api/history").reply((config) => {
      expect(config.headers?.Authorization).toBe("Bearer my-access-token");
      return [200, { items: [] }];
    });

    await api.get("/api/history");
  });

  it("does not attach an Authorization header when no token is stored", async () => {
    apiMock.onGet("/api/history").reply((config) => {
      expect(config.headers?.Authorization).toBeUndefined();
      return [200, { items: [] }];
    });

    await api.get("/api/history");
  });

  it("on 401, refreshes the token and retries the original request once", async () => {
    localStorage.setItem("tv_access_token", "expired-token");
    localStorage.setItem("tv_refresh_token", "valid-refresh-token");

    let historyCallCount = 0;
    apiMock.onGet("/api/history").reply((config) => {
      historyCallCount += 1;
      if (config.headers?.Authorization === "Bearer expired-token") {
        return [401, { detail: "Invalid or expired token" }];
      }
      if (config.headers?.Authorization === "Bearer new-access-token") {
        return [200, { items: ["ok"] }];
      }
      return [500, {}];
    });

    rawAxiosMock.onPost(/\/api\/auth\/refresh$/).reply(200, {
      access_token: "new-access-token",
      refresh_token: "new-refresh-token",
    });

    const response = await api.get("/api/history");

    expect(response.status).toBe(200);
    expect(response.data.items).toEqual(["ok"]);
    expect(historyCallCount).toBe(2); // original + retried
    expect(localStorage.getItem("tv_access_token")).toBe("new-access-token");
    expect(localStorage.getItem("tv_refresh_token")).toBe("new-refresh-token");
  });

  it("clears the session and redirects to /login when refresh itself fails", async () => {
    localStorage.setItem("tv_access_token", "expired-token");
    localStorage.setItem("tv_refresh_token", "invalid-refresh-token");

    apiMock.onGet("/api/history").reply(401, { detail: "Invalid or expired token" });
    rawAxiosMock.onPost(/\/api\/auth\/refresh$/).reply(401, { detail: "Invalid or expired refresh token" });

    await expect(api.get("/api/history")).rejects.toBeTruthy();

    expect(localStorage.getItem("tv_access_token")).toBeNull();
    expect(localStorage.getItem("tv_refresh_token")).toBeNull();
    expect(window.location.href).toBe("/login");
  });

  it("does not attempt a refresh loop when the auth endpoints themselves return 401", async () => {
    apiMock.onPost("/api/auth/login").reply(401, { detail: "Incorrect email or password" });

    await expect(
      api.post("/api/auth/login", { email: "x@example.com", password: "wrong" })
    ).rejects.toBeTruthy();

    // No refresh call should have been attempted
    expect(rawAxiosMock.history.post.length).toBe(0);
  });

  it("deduplicates concurrent 401s into a single refresh call", async () => {
    localStorage.setItem("tv_access_token", "expired-token");
    localStorage.setItem("tv_refresh_token", "valid-refresh-token");

    let refreshCallCount = 0;
    apiMock.onGet("/api/history").reply((config) => {
      if (config.headers?.Authorization === "Bearer expired-token") return [401, {}];
      return [200, { items: [] }];
    });
    rawAxiosMock.onPost(/\/api\/auth\/refresh$/).reply(() => {
      refreshCallCount += 1;
      return [200, { access_token: "new-token", refresh_token: "new-refresh" }];
    });

    await Promise.all([api.get("/api/history"), api.get("/api/history"), api.get("/api/history")]);

    expect(refreshCallCount).toBe(1);
  });
});

describe("extractErrorMessage", () => {
  it("extracts the backend detail message from an axios error", () => {
    const error = {
      isAxiosError: true,
      response: { data: { detail: "Incorrect email or password" } },
      message: "Request failed",
    };
    vi.spyOn(axios, "isAxiosError").mockReturnValue(true);
    expect(extractErrorMessage(error)).toBe("Incorrect email or password");
  });

  it("falls back to a generic message for non-axios errors", () => {
    vi.spyOn(axios, "isAxiosError").mockReturnValue(false);
    expect(extractErrorMessage(new Error("boom"))).toBe("Something went wrong.");
  });
});
