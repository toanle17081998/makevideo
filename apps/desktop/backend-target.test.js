import { createRequire } from "node:module";
import path from "node:path";
import { describe, expect, it } from "vitest";
const { matchesBackend } = createRequire(import.meta.url)("./backend-target.cjs");
const root = path.resolve("test-root");
const a = path.join(root, "workspace-a");
const b = path.join(root, "workspace-b");

describe("desktop backend discovery", () => {
  it("reuses only the matching application and workspace", () => {
    expect(matchesBackend({ root, workspace: a }, root, a)).toBe(true);
  });
  it("rejects a different workspace from the same repository", () => {
    expect(matchesBackend({ root, workspace: a }, root, b)).toBe(false);
    expect(matchesBackend({ root: b, workspace: a }, root, a)).toBe(false);
    expect(matchesBackend({}, root, a)).toBe(false);
  });
});
