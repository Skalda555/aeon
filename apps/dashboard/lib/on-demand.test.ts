import { strict as assert } from "node:assert";
import { describe, it } from "node:test";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { ScheduleEditor } from "../components/ScheduleEditor";
import { parseConfig, updateSkillInConfig } from "./config";

function selectedLabel(schedule: string): string {
  const html = renderToStaticMarkup(createElement(ScheduleEditor, { cron: schedule, onSave: () => {} }));
  const selected = html.match(/<input[^>]*checked=""[^>]*\/><span[^>]*>([^<]+)<\/span>/);
  assert.ok(selected, "a schedule mode should be selected");
  return selected[1];
}

describe("on-demand scheduling", () => {
  it("selects the saved mode when reopening the editor", () => {
    assert.equal(selectedLabel("workflow_dispatch"), "On demand");
    assert.equal(selectedLabel("0 */3 * * *"), "Every");
    assert.equal(selectedLabel("0 12 * * *"), "At");
  });

  it("preserves enabled when saving or replacing an on-demand schedule", () => {
    const yaml = 'skills:\n  example: { enabled: true, schedule: "0 12 * * *" }\n';
    const manual = updateSkillInConfig(yaml, "example", { schedule: "workflow_dispatch" });
    assert.equal(parseConfig(manual).skills.example.enabled, true);
    assert.equal(parseConfig(manual).skills.example.schedule, "workflow_dispatch");
    const scheduled = updateSkillInConfig(manual, "example", { schedule: "0 9 * * *" });
    assert.equal(parseConfig(scheduled).skills.example.schedule, "0 9 * * *");
    assert.equal(parseConfig(scheduled).skills.example.enabled, true);
  });
});
