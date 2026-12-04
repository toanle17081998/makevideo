export interface Layer {
  id: string; name: string; assetId: string; parent: string | null; role: string;
  x: number; y: number; pivotX: number; pivotY: number; rotation: number;
  scale: number; opacity: number; z: number; visible: boolean;
}
export interface Character {
  id: string; name: string; width: number; height: number; description: string;
  palette: string[]; identityRules: string[]; negativePrompt: string;
  approved: boolean; isDemo: boolean; layers: Layer[];
  face: {
    enabled: boolean; x: number; y: number; eyeGap: number; eyeY: number;
    eyeRadius: number; mouthY: number; mouthWidth: number; color: string;
  };
}
export interface Scene {
  id: string; title: string; dialogue: string; duration: number;
  action: string; background: string; camera: string;
  characterX: number; characterY: number; characterScale: number;
  intensity: number; speed: number; transition: number;
  audioAssetId: string | null; audioDuration: number; envelope: number[];
  captions: { start: number; end: number; text: string }[];
}
export interface Project {
  id: string; title: string; prompt: string; language: string;
  width: number; height: number; fps: number; targetDuration: number;
  characterId: string; scenes: Scene[]; revision: number;
  voice: { provider: string; voice: string; rate: number };
  allowExternal: boolean; isDemo: boolean;
}
export interface Asset { id: string; path: string; mime: string; duration?: number; source?: string; name?: string }
export interface MascotPackItem {
  filename: string; label: string; category: string;
}
export interface LessonCard {
  id: string; badge: string; title: string;
  deText: string; viMeaning: string; note: string;
  viIntro: string; viOutro: string;
  deRate: number; repeatSlow: boolean;
  action: string; theme: "ocean" | "indigo" | "emerald" | "amber";
  mascotFile?: string | null;
}
export interface TtsStatus {
  vieneuReady: boolean; piperReady: boolean;
  piperVoices: string[]; defaultPiperVoice: string;
  rolePiperVoices?: Partial<Record<CastActor["rolePreset"], string>>;
  vieneuVoices?: { id: string; label: string }[];
}
export interface CastActor {
  id: string; name: string;
  slot: "left" | "center" | "right";
  rolePreset: "female_teacher" | "male_student" | "euno_bot" | "custom";
  mascotFile?: string | null;
  viVoice: string;
  deVoice?: string;
  deTimbre: "natural" | "female" | "male" | "cute" | "warm";
  enabled?: boolean;
}
export interface DialogueTurn {
  id: string;
  speakerId: string;
  lang: "vi" | "de";
  text: string;
  rate: number;
  emotion: "normal" | "joy" | "study" | "ok" | "sad";
  fx: "none" | "sparkles" | "confetti";
  boardDe: string;
  boardVi: string;
  boardNote: string;
  pauseAfter: number;
  backgroundId?: string | null;
}
export interface BackgroundScene {
  id: string;
  name: string;
  description: string;
  mode: "template" | "image";
  assetId: string | null;
}
export interface Job {
  id: string; project_id: string; projectTitle: string; projectRevision: number; sceneId: string | null;
  status: string; progress: number; stage: string; error: string | null;
  output: null | {
    video: string; audio: string; srt: string; vtt: string; scenes: Scene[]; audioPaths?: Record<string, string>;
    metadata: { format: { duration: string }; streams: { codec_type: string; width?: number; height?: number }[] };
  };
}
export interface Settings {
  openaiModel: string; openaiImageModel: string; openaiBaseUrl: string; geminiModel: string; ollamaModel: string;
  ollamaEndpoint: string; comfyEndpoint: string; hasOpenaiKey: boolean; hasGeminiKey: boolean;
}
