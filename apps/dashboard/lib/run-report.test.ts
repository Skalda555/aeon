import { strict as assert } from "node:assert";
import { test } from "node:test";
import { findRunReport } from "./runs";

const sha = "a".repeat(40);
const line = (step: string, marker: string) => `run\t${step}\t2026-12-05T12:00:00.0000000Z ${marker}`;

test("finds a report for the requested run in the commit step", () => {
  for (const path of ["output/articles/demo.md", "output/.chains/demo.md"]) {
    assert.deepEqual(findRunReport(line("Commit results", `AEON_REPORT 42 2 ${sha} ${path}`), "42"), {
      commit: sha,
      path,
    });
  }
});

test("rejects historical, ambiguous, unrelated and untrusted markers", () => {
  const marker = `AEON_REPORT 42 1 ${sha} output/.chains/demo.md`;
  assert.equal(findRunReport("old log", "42"), null);
  assert.equal(findRunReport(line("Run", marker), "42"), null);
  assert.equal(findRunReport(line("Commit results", marker), "43"), null);
  assert.equal(findRunReport([line("Commit results", marker), line("Commit results", marker)].join("\n"), "42"), null);
  assert.equal(
    findRunReport(line("Commit results", `AEON_REPORT 42 1 ${sha} output/.chains/../secret.md`), "42"),
    null,
  );
});
