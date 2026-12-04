from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from pipeline.voices import DEFAULT_DE_PAUSE, DEFAULT_DE_RATE, ROLE_VOICES


def new_id() -> str:
    return uuid4().hex


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Action(StrEnum):
    idle = "idle"
    talk = "talk"
    wave = "wave"
    point = "point"
    nod = "nod"


class Layer(Model):
    id: str = Field(default_factory=new_id, max_length=80)
    name: str = Field(default="Layer", max_length=100)
    assetId: str
    parent: str | None = None
    role: str = Field(default="body", pattern="^(body|head|arm|logo|accessory)$")
    x: float = Field(default=200, ge=-4000, le=4000)
    y: float = Field(default=250, ge=-4000, le=4000)
    pivotX: float = Field(default=0.5, ge=0, le=1)
    pivotY: float = Field(default=0.5, ge=0, le=1)
    rotation: float = Field(default=0, ge=-360, le=360)
    scale: float = Field(default=1, gt=0, le=10)
    opacity: float = Field(default=1, ge=0, le=1)
    z: int = 0
    visible: bool = True


class Face(Model):
    enabled: bool = False
    x: float = Field(default=200, ge=-4000, le=4000)
    y: float = Field(default=160, ge=-4000, le=4000)
    eyeGap: float = Field(default=46, ge=1, le=500)
    eyeY: float = Field(default=-20, ge=-500, le=500)
    eyeRadius: float = Field(default=14, ge=1, le=200)
    mouthY: float = Field(default=36, ge=-500, le=500)
    mouthWidth: float = Field(default=30, ge=1, le=300)
    color: str = Field(default="#102734", pattern=r"^#[0-9a-fA-F]{6}$")


class Character(Model):
    id: str = Field(default_factory=new_id, pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    name: str = Field(max_length=150)
    width: int = Field(default=400, ge=32, le=4096)
    height: int = Field(default=500, ge=32, le=4096)
    description: str = Field(default="", max_length=6000)
    palette: list[str] = Field(default_factory=list, max_length=20)
    identityRules: list[str] = Field(default_factory=list, max_length=50)
    negativePrompt: str = Field(default="", max_length=4000)
    approved: bool = False
    isDemo: bool = False
    layers: list[Layer] = Field(min_length=1, max_length=64)
    face: Face = Field(default_factory=Face)

    @model_validator(mode="after")
    def validate_hierarchy(self):
        by_id = {layer.id: layer for layer in self.layers}
        if len(by_id) != len(self.layers):
            raise ValueError("Duplicate layer ID")
        for layer in self.layers:
            visited = {layer.id}
            parent = layer.parent
            while parent:
                if parent not in by_id or parent in visited:
                    raise ValueError("Missing parent or cyclic layer hierarchy")
                visited.add(parent)
                parent = by_id[parent].parent
        return self


class Caption(Model):
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    text: str = Field(max_length=300)

    @model_validator(mode="after")
    def ordered(self):
        if self.end <= self.start:
            raise ValueError("Caption end must follow start")
        return self


class Scene(Model):
    id: str = Field(default_factory=new_id, pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    title: str = Field(default="Scene", max_length=150)
    dialogue: str = Field(default="", max_length=3000)
    duration: float = Field(default=5, ge=0.5, le=180)
    action: Action = Action.talk
    background: str = Field(default="#12313a", pattern=r"^#[0-9a-fA-F]{6}$")
    characterX: float = Field(default=0.5, ge=-1, le=2)
    characterY: float = Field(default=0.55, ge=-1, le=2)
    characterScale: float = Field(default=0.85, ge=0.05, le=3)
    intensity: float = Field(default=1, ge=0, le=3)
    speed: float = Field(default=1, gt=0, le=5)
    camera: str = Field(default="static", pattern="^(static|slow_zoom_in)$")
    transition: float = Field(default=0.25, ge=0, le=2)
    audioAssetId: str | None = None
    audioDuration: float = Field(default=0, ge=0, le=180)
    envelope: list[float] = Field(default_factory=list, max_length=20000)
    captions: list[Caption] = Field(default_factory=list, max_length=200)


class Voice(Model):
    provider: str = Field(default="demo", pattern="^(demo|openai|edge|import|vieneu|piper)$")
    voice: str = Field(default="vi-VN-HoaiMyNeural", max_length=100)
    rate: float = Field(default=1, ge=0.5, le=2)


class Project(Model):
    id: str = Field(default_factory=new_id, pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    title: str = Field(default="Dự án mới", max_length=150)
    prompt: str = Field(default="", max_length=12000)
    language: str = Field(default="vi-VN", pattern="^(vi-VN|en-US|de-DE)$")
    width: int = Field(default=1080, ge=128, le=3840, multiple_of=2)
    height: int = Field(default=1920, ge=128, le=3840, multiple_of=2)
    fps: int = Field(default=30)
    targetDuration: float = Field(default=30, ge=1, le=180)
    characterId: str
    scenes: list[Scene] = Field(min_length=1, max_length=30)
    voice: Voice = Field(default_factory=Voice)
    allowExternal: bool = False
    isDemo: bool = False
    revision: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_project(self):
        if self.fps not in (24, 25, 30, 60):
            raise ValueError("FPS must be 24, 25, 30 or 60")
        if len({s.id for s in self.scenes}) != len(self.scenes):
            raise ValueError("Duplicate scene ID")
        if sum(s.duration for s in self.scenes) > 600:
            raise ValueError("Lite project limit: 600 seconds")
        return self


class PlanRequest(Model):
    prompt: str = Field(min_length=1, max_length=12000)
    provider: str = Field(default="demo", pattern="^(manual|demo|openai|gemini|ollama)$")
    characterId: str
    targetDuration: float = Field(default=30, ge=3, le=180)
    language: str = Field(default="vi-VN", pattern="^(vi-VN|en-US|de-DE)$")
    width: int = 1080
    height: int = 1920
    allowExternal: bool = False


class RenderRequest(Model):
    sceneId: str | None = None


class LessonCard(Model):
    id: str = Field(default_factory=new_id, pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    badge: str = Field(default="BÀI HỌC", max_length=80)
    title: str = Field(default="Mẫu câu giao tiếp", max_length=150)
    deText: str = Field(min_length=1, max_length=400)
    viMeaning: str = Field(min_length=1, max_length=400)
    note: str = Field(default="", max_length=300)
    viIntro: str = Field(default="", max_length=1000)
    viOutro: str = Field(default="", max_length=1000)
    deRate: float = Field(default=DEFAULT_DE_RATE, ge=0.5, le=1.5)
    repeatSlow: bool = False
    action: Action = Action.wave
    theme: str = Field(default="ocean", pattern="^(ocean|indigo|emerald|amber)$")
    mascotFile: str | None = Field(default=None, max_length=200)


class LessonBuildRequest(Model):
    title: str = Field(default="Học tiếng Đức cùng Mascot", min_length=1, max_length=150)
    characterId: str | None = None
    mascotFile: str | None = Field(default=None, max_length=200)
    width: int = Field(default=1080, ge=360, le=3840, multiple_of=2)
    height: int = Field(default=1920, ge=360, le=3840, multiple_of=2)
    fps: int = Field(default=30)
    burnSubtitles: bool = True
    bgmAssetId: str | None = None
    bgmVolume: float = Field(default=0.2, ge=0.0, le=0.8)
    viProvider: str = Field(default="vieneu", pattern="^(vieneu|edge|openai|silent)$")
    deProvider: str = Field(default="piper", pattern="^(piper|edge|openai|silent)$")
    deVoice: str = Field(default="de_DE-thorsten-medium", max_length=100)
    allowExternal: bool = False
    cards: list[LessonCard] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def validate_lesson(self):
        if not self.characterId and not self.mascotFile:
            raise ValueError("Vui lòng chọn nhân vật mascot")
        if self.fps not in (24, 25, 30, 60):
            raise ValueError("FPS must be 24, 25, 30 or 60")
        if (self.viProvider in ("edge", "openai") or self.deProvider in ("edge", "openai")) and not self.allowExternal:
            raise ValueError("Online TTS requires explicit network permission (allowExternal)")
        return self


class CastActor(Model):
    id: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,50}$")
    name: str = Field(min_length=1, max_length=80)
    slot: str = Field(default="left", pattern="^(left|center|right)$")
    rolePreset: str = Field(default="female_teacher", pattern="^(female_teacher|male_student|euno_bot|custom)$")
    mascotFile: str | None = Field(default=None, max_length=200)
    viVoice: str = Field(default="Trúc Ly", max_length=80)
    deVoice: str = Field(default="", max_length=100, pattern=r"^[a-zA-Z0-9_-]*$")
    deTimbre: str = Field(default="female", pattern="^(natural|female|male|cute|warm)$")

    @model_validator(mode="before")
    @classmethod
    def role_voice_defaults(cls, values):
        if not isinstance(values, dict):
            return values
        data = dict(values)
        for key, value in ROLE_VOICES.get(data.get("rolePreset", "female_teacher"), ROLE_VOICES["custom"]).items():
            data.setdefault(key, value)
        return data


class DialogueTurn(Model):
    id: str = Field(default_factory=new_id, pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    speakerId: str = Field(min_length=1, max_length=50)
    lang: str = Field(default="vi", pattern="^(vi|de)$")
    text: str = Field(min_length=1, max_length=800)
    rate: float = Field(default=1.0, ge=0.5, le=1.6)
    emotion: str = Field(default="normal", pattern="^(normal|joy|study|ok|sad)$")
    fx: str = Field(default="none", pattern="^(none|sparkles|confetti)$")
    boardDe: str = Field(default="", max_length=300)
    boardVi: str = Field(default="", max_length=300)
    boardNote: str = Field(default="", max_length=300)
    pauseAfter: float = Field(default=0.26, ge=0.0, le=2.5)
    backgroundId: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{1,80}$")

    @model_validator(mode="before")
    @classmethod
    def german_learning_pace(cls, values):
        if not isinstance(values, dict) or values.get("lang") != "de":
            return values
        data = dict(values)
        data.setdefault("rate", DEFAULT_DE_RATE)
        data.setdefault("pauseAfter", DEFAULT_DE_PAUSE)
        return data


class BackgroundScene(Model):
    id: str = Field(default_factory=new_id, pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    mode: str = Field(default="template", pattern="^(template|image)$")
    assetId: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{1,80}$")

    @model_validator(mode="after")
    def require_image(self):
        if self.mode == "image" and not self.assetId:
            raise ValueError("Cảnh dùng ảnh nền cần tải hoặc tạo ảnh trước")
        return self


class ImageModelRequest(Model):
    allowExternal: bool = False


class BackgroundGenerationRequest(ImageModelRequest):
    model: str = Field(min_length=1, max_length=120, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/-]*$")
    description: str = Field(min_length=1, max_length=2000)
    aspectRatio: str = Field(default="9:16", pattern="^(9:16|16:9)$")


class ShowBuildRequest(Model):
    title: str = Field(default="Lớp học tiếng Đức vui nhộn cùng EUNO", min_length=1, max_length=150)
    setting: str = Field(default="classroom", pattern="^(classroom|cafe|berlin_street|park)$")
    width: int = Field(default=1080, ge=360, le=3840, multiple_of=2)
    height: int = Field(default=1920, ge=360, le=3840, multiple_of=2)
    fps: int = Field(default=30)
    burnSubtitles: bool = True
    enableSfx: bool = True
    autoBgm: bool = True
    bgmAssetId: str | None = None
    bgmVolume: float = Field(default=0.18, ge=0.0, le=0.8)
    viProvider: str = Field(default="vieneu", pattern="^(vieneu|edge|openai|silent)$")
    deProvider: str = Field(default="piper", pattern="^(piper|edge|openai|silent)$")
    deVoice: str = Field(default="de_DE-thorsten-medium", max_length=100)
    allowExternal: bool = False
    cast: list[CastActor] = Field(min_length=1, max_length=3)
    turns: list[DialogueTurn] = Field(min_length=1, max_length=40)
    backgrounds: list[BackgroundScene] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_show(self):
        if self.fps not in (24, 25, 30, 60):
            raise ValueError("FPS must be 24, 25, 30 or 60")
        actor_ids = {a.id for a in self.cast}
        if len(actor_ids) != len(self.cast):
            raise ValueError("Trùng ID nhân vật trên sân khấu")
        slots = {a.slot for a in self.cast}
        if len(slots) != len(self.cast):
            raise ValueError("Mỗi nhân vật trên sân khấu cần đứng ở 1 vị trí riêng (Trái / Giữa / Phải)")
        for t in self.turns:
            if t.speakerId not in actor_ids:
                raise ValueError(f"Nhân vật '{t.speakerId}' trong câu thoại chưa có trên sân khấu")
        background_ids = {b.id for b in self.backgrounds}
        if len(background_ids) != len(self.backgrounds):
            raise ValueError("Trùng ID bối cảnh")
        if self.backgrounds and any(t.backgroundId and t.backgroundId not in background_ids for t in self.turns):
            raise ValueError("Câu thoại tham chiếu bối cảnh không tồn tại")
        if (self.viProvider in ("edge", "openai") or self.deProvider in ("edge", "openai")) and not self.allowExternal:
            raise ValueError("Online TTS requires explicit network permission (allowExternal)")
        return self


class Settings(Model):
    openaiModel: str = Field(default="gpt-6.2-astra", min_length=1, max_length=100)
    openaiImageModel: str = Field(default="gpt-image-2", min_length=1, max_length=120,
                                 pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._:/-]*$")
    openaiBaseUrl: str = Field(default="https://api.aixingialaire.shop/v1", min_length=8, max_length=250)
    geminiModel: str = Field(default="gemini-2.5-flash", min_length=1, max_length=100)
    ollamaModel: str = Field(default="qwen3:8b", min_length=1, max_length=100)
    ollamaEndpoint: str = Field(default="http://127.0.0.1:11434", max_length=200)
    comfyEndpoint: str = Field(default="http://127.0.0.1:8188", max_length=200)


class SettingsUpdate(Settings):
    openaiKey: str | None = Field(default=None, max_length=500)
    geminiKey: str | None = Field(default=None, max_length=500)


class ScriptParseRequest(Model):
    rawText: str = Field(min_length=1, max_length=12000)
    mode: str = Field(default="offline", pattern="^(offline|ai)$")
    allowExternal: bool = False
    cast: list[CastActor] = Field(default_factory=list, max_length=3)
