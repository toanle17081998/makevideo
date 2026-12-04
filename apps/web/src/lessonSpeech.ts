import type { CastActor, DialogueTurn } from "./types";

export const DEFAULT_DE_RATE = 0.75;
export const DEFAULT_DE_PAUSE = 0.55;

export const ROLE_SPEECH: Record<CastActor["rolePreset"], Pick<CastActor, "viVoice" | "deTimbre">> = {
  female_teacher: { viVoice: "Trúc Ly", deTimbre: "female" },
  male_student: { viVoice: "Hải Đăng", deTimbre: "male" },
  euno_bot: { viVoice: "Adam bựa", deTimbre: "cute" },
  custom: { viVoice: "Trúc Ly", deTimbre: "female" },
};

export function applyGermanLearningPace(turns: DialogueTurn[]): DialogueTurn[] {
  return turns.map(turn => turn.lang === "de"
    ? { ...turn, rate: DEFAULT_DE_RATE, pauseAfter: DEFAULT_DE_PAUSE }
    : turn);
}
