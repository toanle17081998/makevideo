import { describe, expect, it } from "vitest";
import { applyGermanLearningPace, ROLE_SPEECH } from "./lessonSpeech";
import type { DialogueTurn } from "./types";

describe("character speech", () => {
  it("assigns separate Vietnamese voices and German profiles to the three roles", () => {
    const roles = [ROLE_SPEECH.female_teacher, ROLE_SPEECH.male_student, ROLE_SPEECH.euno_bot];
    expect(new Set(roles.map(role => role.viVoice)).size).toBe(3);
    expect(new Set(roles.map(role => role.deTimbre)).size).toBe(3);
  });

  it("slows only German dialogue without mutating the original turns", () => {
    const turns = [
      { id: "vi", lang: "vi", rate: 1, pauseAfter: 0.25 },
      { id: "de", lang: "de", rate: 0.9, pauseAfter: 0.3 },
    ] as DialogueTurn[];
    const next = applyGermanLearningPace(turns);
    expect(next[0]).toBe(turns[0]);
    expect(next[1]).toEqual({ ...turns[1], rate: 0.75, pauseAfter: 0.55 });
    expect(turns[1].rate).toBe(0.9);
  });
});
