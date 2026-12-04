import { useEffect, useRef, useState } from "react";
import {
  ArrowDownIcon, ArrowUpIcon, DownloadIcon, EyeOpenIcon, MagicWandIcon,
  PlusIcon, ReloadIcon, TrashIcon, UploadIcon, VideoIcon,
} from "@radix-ui/react-icons";
import { api, fileUrl, mascotPackUrl } from "./api";
import { DEFAULT_DE_PAUSE, DEFAULT_DE_RATE } from "./lessonSpeech";
import LiveShowPreview, { type ShowPreviewData } from "./LiveShowPreview";
import BackgroundStudio from "./BackgroundStudio";
import type { Asset, BackgroundScene, CastActor, Character, DialogueTurn, Job, TtsStatus } from "./types";

const SETTING_LABELS: Record<string, string> = {
  cafe: "☕ Quán Cà Phê Berlin",
  classroom: "🏫 Lớp Học TELCROOM",
  berlin_street: "🏙️ Đường Phố Nước Đức",
  park: "🍂 Công Viên Mùa Thu",
};

interface Props {
  characters: Character[];
  assets: Asset[];
  jobs: Job[];
  onRefresh: () => Promise<void>;
  onError: (err: unknown) => void;
  onMessage: (msg: string) => void;
}

export default function LessonStudio({ assets, jobs, onRefresh, onError, onMessage }: Props) {
  const [pastedScript, setPastedScript] = useState<string>("");
  const [title, setTitle] = useState<string>("");
  const [setting, setSetting] = useState<"cafe" | "classroom" | "berlin_street" | "park">("classroom");
  const [cast, setCast] = useState<CastActor[]>([]);
  const [turns, setTurns] = useState<DialogueTurn[]>([]);
  const [backgrounds, setBackgrounds] = useState<BackgroundScene[]>([]);
  const [backgroundVersion, setBackgroundVersion] = useState(0);
  const [ttsStatus, setTtsStatus] = useState<TtsStatus | null>(null);

  const [format, setFormat] = useState<"1080x1920" | "1920x1080">("1080x1920");
  const [enableSfx, setEnableSfx] = useState(true);
  const [autoBgm, setAutoBgm] = useState(true);
  const [bgmAssetId, setBgmAssetId] = useState("");
  const [burnSubs, setBurnSubs] = useState(true);
  const [allowAi, setAllowAi] = useState(true);
  const [openBoards, setOpenBoards] = useState<Record<string, boolean>>({});

  const [parsing, setParsing] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewData, setPreviewData] = useState<ShowPreviewData | null>(null);
  const [previewStale, setPreviewStale] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);

  const bgmInput = useRef<HTMLInputElement>(null);
  const previewBoxRef = useRef<HTMLDivElement>(null);
  const resultRef = useRef<HTMLDivElement>(null);
  const draftRevision = useRef(0);
  const previewRequest = useRef(0);

  useEffect(() => {
    api<TtsStatus>("/tts-status").then(setTtsStatus).catch(() => {});
  }, []);

  const bgmAssets = assets.filter(a => a.source === "bgm-upload");
  const showJobs = jobs.filter(j => j.project_id.startsWith("lesson_show_"));
  const currentJob = activeJobId ? jobs.find(j => j.id === activeJobId) ?? null : showJobs[0] ?? null;

  const markPreviewStale = () => {
    draftRevision.current += 1;
    setPreviewStale(true);
  };

  const actorThumb = (actor: CastActor) => {
    if (actor.rolePreset === "female_teacher") return mascotPackUrl("EUNO_Female_teacher.png");
    if (actor.rolePreset === "male_student") return mascotPackUrl("EUNO_Male_teacher.png");
    return mascotPackUrl("EUNO_Ger_1.png");
  };

  const updateTurn = (id: string, patch: Partial<DialogueTurn>) => {
    setTurns(list => list.map(t => (t.id === id ? { ...t, ...patch } : t)));
    markPreviewStale();
  };

  const updateBackground = (id: string, patch: Partial<BackgroundScene>) => {
    setBackgrounds(list => list.map(scene => scene.id === id ? { ...scene, ...patch } : scene));
    markPreviewStale();
  };

  const addBackground = () => {
    setBackgrounds(list => [...list, {
      id: crypto.randomUUID().replaceAll("-", ""), name: `Bối cảnh ${list.length + 1}`,
      description: "", mode: "template", assetId: null,
    }]);
    markPreviewStale();
  };

  const moveTurn = (index: number, delta: number) => {
    const nextIdx = index + delta;
    if (nextIdx < 0 || nextIdx >= turns.length) return;
    const copy = [...turns];
    [copy[index], copy[nextIdx]] = [copy[nextIdx], copy[index]];
    setTurns(copy);
    markPreviewStale();
  };

  const addTurn = () => {
    if (!cast.length) return;
    const lastSpeaker = turns[turns.length - 1]?.speakerId;
    const nextSpeaker = cast.find(a => a.id !== lastSpeaker)?.id ?? cast[0].id;
    setTurns([
      ...turns,
      {
        id: crypto.randomUUID().replaceAll("-", ""),
        speakerId: nextSpeaker,
        lang: "vi",
        text: "",
        rate: 1.0,
        emotion: "normal",
        fx: "none",
        boardDe: "",
        boardVi: "",
        boardNote: "",
        pauseAfter: 0.26,
        backgroundId: turns[turns.length - 1]?.backgroundId ?? backgrounds[0]?.id ?? null,
      },
    ]);
    markPreviewStale();
  };

  const handleParseScript = async (mode: "offline" | "ai") => {
    const textToParse = pastedScript.trim();
    if (!textToParse) {
      onError("Bạn hãy dán kịch bản mới vào ô nhập trước nhé!");
      return;
    }
    setParsing(true);
    try {
      const res = await api<{
        title: string;
        setting: "cafe" | "classroom" | "berlin_street" | "park";
        cast: CastActor[];
        turns: DialogueTurn[];
        backgrounds: BackgroundScene[];
      }>("/shows/parse", "POST", {
        rawText: textToParse,
        mode,
        allowExternal: mode === "ai" ? allowAi : false,
      });
      setTitle(res.title || "Học tiếng Đức cùng EUNO");
      setSetting(res.setting || "classroom");
      setCast(res.cast);
      setTurns(res.turns);
      setBackgrounds(res.backgrounds ?? []);
      setBackgroundVersion(version => version + 1);
      draftRevision.current += 1;
      previewRequest.current += 1;
      setPreviewLoading(false);
      setPreviewData(null);
      setPreviewStale(false);
      onMessage(
        `Đã tự động dựng bối cảnh "${SETTING_LABELS[res.setting] ?? res.setting}", phân vai ${res.cast.length} nhân vật (mỗi người 1 giọng riêng) và ${res.turns.length} lượt thoại! Bấm "Xem Trước Video" bên dưới để duyệt nhé.`
      );
    } catch (err) {
      onError(err);
    } finally {
      setParsing(false);
    }
  };

  const buildPayload = () => {
    if (!cast.length || !turns.length) {
      throw new Error("Bạn hãy dán kịch bản và bấm Phân tích kịch bản trước nhé!");
    }
    const emptyIdx = turns.findIndex(t => !t.text.trim());
    if (emptyIdx !== -1) {
      throw new Error(`Lượt thoại số ${emptyIdx + 1} đang để trống nội dung, bạn điền câu nói vào nhé!`);
    }
    if (backgrounds.some(scene => !scene.name.trim())) throw new Error("Hãy đặt tên cho từng bối cảnh.");
    const [width, height] = format.split("x").map(Number);
    return {
      title: title.trim() || "Học tiếng Đức cùng EUNO",
      setting,
      width,
      height,
      fps: 30,
      burnSubtitles: burnSubs,
      enableSfx,
      autoBgm: !bgmAssetId && autoBgm,
      bgmAssetId: bgmAssetId || null,
      bgmVolume: 0.18,
      viProvider: ttsStatus?.vieneuReady === false ? "silent" : "vieneu",
      deProvider: ttsStatus?.piperReady === false ? "silent" : "piper",
      deVoice: ttsStatus?.defaultPiperVoice || "de_DE-thorsten-medium",
      allowExternal: false,
      cast,
      turns,
      backgrounds,
    };
  };

  const handleBuildPreview = async () => {
    let payload;
    try {
      payload = buildPayload();
    } catch (err) {
      onError(err);
      return;
    }
    setPreviewLoading(true);
    const requestedRevision = draftRevision.current;
    const requestId = ++previewRequest.current;
    try {
      const preview = await api<ShowPreviewData>("/shows/preview", "POST", payload);
      if (previewRequest.current !== requestId) return;
      setPreviewData(preview);
      setPreviewStale(draftRevision.current !== requestedRevision);
      onMessage("Đã dựng xong Bản Xem Trước! Bấm nút Phát thử bên dưới để duyệt trước khi xuất MP4.");
      window.setTimeout(() => previewBoxRef.current?.scrollIntoView({ behavior: "smooth", block: "center" }), 120);
    } catch (err) {
      onError(err);
    } finally {
      if (previewRequest.current === requestId) setPreviewLoading(false);
    }
  };

  const handleRenderMp4 = async () => {
    let payload;
    try {
      payload = buildPayload();
    } catch (err) {
      onError(err);
      return;
    }
    setSubmitting(true);
    try {
      const job = await api<Job>("/shows/jobs", "POST", payload);
      setActiveJobId(job.id);
      await onRefresh();
      onMessage("Đang xuất file Video MP4 hoàn chỉnh! Bạn chờ khoảng 25–45 giây bên dưới nhé.");
      window.setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 150);
    } catch (err) {
      onError(err);
    } finally {
      setSubmitting(false);
    }
  };

  const handleUploadBgm = async (file: File) => {
    setSubmitting(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const created = await api<Asset>("/bgm", "POST", form);
      await onRefresh();
      setBgmAssetId(created.id);
      setAutoBgm(false);
      markPreviewStale();
      onMessage("Đã tải nhạc nền riêng thành công!");
    } catch (err) {
      onError(err);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="panel-page lesson-page">
      {/* EUNO HERO BANNER */}
      <div className="euno-hero">
        <div className="euno-hero-mascot">
          <img src={mascotPackUrl("EUNO_Ger_1.png")} alt="Mascot EUNO" />
        </div>
        <div className="euno-hero-copy">
          <div className="euno-pill-row">
            <span className="euno-badge">⚡ EUES · TELCROOM</span>
            <span className={`tts-pill ${ttsStatus?.vieneuReady ? "ok" : "warn"}`}>
              <i /> Giọng Việt VieNeu: {ttsStatus ? (ttsStatus.vieneuReady ? "Sẵn sàng" : "Chưa bật") : "..."}
            </span>
            <span className={`tts-pill ${ttsStatus?.piperReady ? "ok" : "warn"}`}>
              <i /> Giọng Đức Piper: {ttsStatus ? (ttsStatus.piperReady ? "Sẵn sàng" : "Chưa có") : "..."}
            </span>
          </div>
          <h1>Xưởng Phim Hoạt Hình Học Tiếng Đức Cùng EUNO</h1>
          <p className="lesson-lead">
            Dán kịch bản mới của bạn vào bên dưới — hệ thống sẽ <strong>tự động chọn bối cảnh, phân vai nhân vật EUNO, gán giọng đọc riêng & hiệu ứng</strong>, cho bạn <strong>Xem trước (Preview)</strong> rồi mới xuất MP4.
          </p>
        </div>
      </div>

      {/* BƯỚC 1: DÁN KỊCH BẢN MỚI */}
      <div className="step-box">
        <div className="step-header">
          <span className="step-num">1</span>
          <div>
            <h2>Dán Kịch Bản Mới Của Bạn</h2>
            <p className="muted">
              Dán lời thoại các nhân vật hoặc danh sách câu tiếng Đức – tiếng Việt. Bối cảnh và giọng nhân vật sẽ được dựng tự động theo đúng kịch bản bạn dán.
            </p>
          </div>
          {turns.length > 0 ? (
            <button
              type="button"
              onClick={() => {
                setPastedScript("");
                setTurns([]);
                setCast([]);
                setBackgrounds([]);
                setBackgroundVersion(version => version + 1);
                draftRevision.current += 1;
                previewRequest.current += 1;
                setPreviewLoading(false);
                setTitle("");
                setPreviewData(null);
                setPreviewStale(false);
              }}
            >
              Xoá làm kịch bản mới
            </button>
          ) : null}
        </div>

        <div className="paste-studio-box" style={{ marginBottom: turns.length ? 20 : 0 }}>
          <textarea
            rows={8}
            className="paste-textarea"
            value={pastedScript}
            onChange={e => setPastedScript(e.target.value)}
            placeholder="Dán nội dung kịch bản bài học tiếng Đức của bạn vào đây..."
            aria-label="Nội dung kịch bản"
          />
          <p className="muted">
            Đổi địa điểm bằng dòng <code>[Cảnh 1: Quầy vé sân bay]</code>, <code>[Cảnh 2: Trong toa tàu]</code>.
            Mỗi cảnh có ảnh nền riêng; các dòng mô tả cảnh không được đọc thành lời thoại.
          </p>
          <div className="paste-actions-bar">
            <button
              type="button"
              className="primary"
              disabled={parsing || !pastedScript.trim()}
              onClick={() => handleParseScript("offline")}
            >
              ⚡ {parsing ? "Đang dựng kịch bản..." : "Phân Tích & Tự Dàn Cảnh Theo Kịch Bản"}
            </button>
            <button
              type="button"
              className="ai-btn"
              disabled={parsing || !pastedScript.trim()}
              onClick={() => handleParseScript("ai")}
            >
              <MagicWandIcon /> Dùng AI Đạo Diễn Sáng Tạo / Chuyển Thể Kịch Bản
            </button>
            <label className="check" style={{ margin: 0, fontSize: 11.5 }}>
              <input type="checkbox" checked={allowAi} onChange={e => setAllowAi(e.target.checked)} />
              Cho phép gửi kịch bản tới AI khi bấm nút AI
            </label>
          </div>
        </div>

        {turns.length > 0 && cast.length > 0 ? (
          <>
            <label className="lesson-title-field">
              Tiêu đề tập phim (Tự rút từ kịch bản · Có thể sửa)
              <input
                value={title}
                onChange={e => { setTitle(e.target.value); markPreviewStale(); }}
              />
            </label>

            <div className="auto-stage-summary">
              <span className="muted" style={{ fontSize: 12 }}>Tự động dàn cảnh từ kịch bản:</span>
              <span className="summary-chip">{backgrounds.length} bối cảnh · nền mẫu dự phòng: {SETTING_LABELS[setting] ?? setting}</span>
              {cast.map(actor => (
                <span key={actor.id} className="summary-chip">
                  <img src={actorThumb(actor)} alt="" />
                  {actor.name} · Giọng {actor.viVoice}
                </span>
              ))}
            </div>

            <BackgroundStudio
              key={backgroundVersion}
              scenes={backgrounds} turns={turns} assets={assets}
              aspectRatio={format === "1080x1920" ? "9:16" : "16:9"}
              onChange={updateBackground} onAdd={addBackground}
              onRefresh={onRefresh} onError={onError}
            />

            <div className="turns-header-row">
              <h3>🎬 Phân cảnh hội thoại đã dựng ({turns.length} lượt nói)</h3>
            </div>

            <div className="dialogue-list">
              {turns.map((turn, idx) => {
                const speaker = cast.find(c => c.id === turn.speakerId) ?? cast[0];
                const showBoardFields = Boolean(openBoards[turn.id] || turn.boardDe || turn.boardVi);
                return (
                  <article key={turn.id} className={`turn-row slot-accent-${speaker?.slot ?? "left"}`}>
                    <div className="turn-avatar">
                      <img src={speaker ? actorThumb(speaker) : ""} alt="" />
                      <span>#{idx + 1}</span>
                    </div>

                    <div className="turn-body">
                      <div className="turn-controls-top">
                        <select
                          className="speaker-select"
                          value={turn.speakerId}
                          onChange={e => updateTurn(turn.id, { speakerId: e.target.value })}
                          aria-label={`Người nói lượt ${idx + 1}`}
                        >
                          {cast.map(a => (
                            <option key={a.id} value={a.id}>🗣️ {a.name} ({a.viVoice})</option>
                          ))}
                        </select>

                        <select
                          className="lang-select"
                          value={turn.lang}
                          onChange={e => {
                            const lang = e.target.value as "vi" | "de";
                            updateTurn(turn.id, {
                              lang,
                              rate: lang === "de" ? DEFAULT_DE_RATE : 1.0,
                              pauseAfter: lang === "de" ? DEFAULT_DE_PAUSE : 0.26,
                            });
                          }}
                          aria-label={`Ngôn ngữ lượt ${idx + 1}`}
                        >
                          <option value="vi">🇻🇳 Tiếng Việt</option>
                          <option value="de">🇩🇪 Tiếng Đức</option>
                        </select>

                        <select
                          aria-label={`Bối cảnh lượt ${idx + 1}`}
                          value={turn.backgroundId ?? ""}
                          onChange={event => updateTurn(turn.id, { backgroundId: event.target.value || null })}
                        >
                          <option value="">Giữ bối cảnh trước</option>
                          {backgrounds.map(scene => <option key={scene.id} value={scene.id}>{scene.name}</option>)}
                        </select>

                        <select
                          className="fx-select"
                          value={`${turn.emotion}:${turn.fx}`}
                          onChange={e => {
                            const [emotion, fx] = e.target.value.split(":") as [DialogueTurn["emotion"], DialogueTurn["fx"]];
                            updateTurn(turn.id, { emotion, fx });
                          }}
                          aria-label={`Biểu cảm & FX lượt ${idx + 1}`}
                        >
                          <option value="normal:none">🙂 Tự nhiên</option>
                          <option value="normal:sparkles">✨ Sao lấp lánh</option>
                          <option value="joy:confetti">🎉 Nổ pháo giấy!</option>
                          <option value="joy:none">😄 Vui vẻ</option>
                          <option value="study:none">📚 Chăm chú</option>
                          <option value="sad:none">😅 Bối rối</option>
                        </select>

                        <button
                          type="button"
                          className={`board-toggle ${showBoardFields ? "active" : ""}`}
                          onClick={() => setOpenBoards(prev => ({ ...prev, [turn.id]: !showBoardFields }))}
                        >
                          📌 {showBoardFields ? "Đang hiện trên bảng" : "Ghim lên bảng"}
                        </button>

                        <div className="card-actions">
                          <button type="button" title="Lên trên" onClick={() => moveTurn(idx, -1)} disabled={idx === 0}><ArrowUpIcon /></button>
                          <button type="button" title="Xuống dưới" onClick={() => moveTurn(idx, 1)} disabled={idx === turns.length - 1}><ArrowDownIcon /></button>
                          <button
                            type="button"
                            className="danger"
                            title="Xóa lượt nói này"
                            disabled={turns.length === 1}
                            onClick={() => { setTurns(turns.filter(t => t.id !== turn.id)); markPreviewStale(); }}
                          >
                            <TrashIcon />
                          </button>
                        </div>
                      </div>

                      <textarea
                        rows={2}
                        className={turn.lang === "de" ? "turn-text de-turn" : "turn-text"}
                        value={turn.text}
                        onChange={e => updateTurn(turn.id, { text: e.target.value })}
                      />

                      {showBoardFields ? (
                        <div className="board-editor-box">
                          <label>
                            Câu Tiếng Đức trên bảng lớn
                            <input
                              value={turn.boardDe}
                              onChange={e => updateTurn(turn.id, { boardDe: e.target.value })}
                            />
                          </label>
                          <label>
                            Nghĩa Tiếng Việt trên bảng
                            <input
                              value={turn.boardVi}
                              onChange={e => updateTurn(turn.id, { boardVi: e.target.value })}
                            />
                          </label>
                          <label>
                            Ghi chú nhỏ
                            <input
                              value={turn.boardNote}
                              onChange={e => updateTurn(turn.id, { boardNote: e.target.value })}
                            />
                          </label>
                        </div>
                      ) : null}
                    </div>
                  </article>
                );
              })}
            </div>

            <button type="button" className="add-card-btn" onClick={addTurn}>
              <PlusIcon /> Thêm 1 lượt thoại nữa
            </button>
          </>
        ) : null}
      </div>

      {/* BƯỚC 2: XEM TRƯỚC (PREVIEW) RỒI MỚI RENDER MP4 (Hiện ngay khi đã phân tích kịch bản) */}
      {turns.length > 0 ? (
        <div className="step-box" ref={previewBoxRef}>
          <div className="step-header">
            <span className="step-num">2</span>
            <div>
              <h2>Xem Trước Video (Live Preview) → Duyệt Xong Mới Xuất MP4</h2>
              <p className="muted">
                Kiểm tra chuyển động nhân vật, bối cảnh, giọng đọc từng vai & hiệu ứng ngay trên trình duyệt trước khi bấm kết xuất MP4.
              </p>
            </div>
          </div>

          <div className="format-row">
            <button
              type="button"
              className={`format-card ${format === "1080x1920" ? "selected" : ""}`}
              onClick={() => { setFormat("1080x1920"); markPreviewStale(); }}
            >
              <strong>📱 Dọc điện thoại (9:16 · 1080×1920)</strong>
              <span>TikTok, Facebook Reels, YouTube Shorts</span>
            </button>
            <button
              type="button"
              className={`format-card ${format === "1920x1080" ? "selected" : ""}`}
              onClick={() => { setFormat("1920x1080"); markPreviewStale(); }}
            >
              <strong>🖥️ Ngang màn hình rộng (16:9 · 1920×1080)</strong>
              <span>YouTube, bài giảng TELCROOM</span>
            </button>
          </div>

          <div className="fx-toggles-grid">
            <label className="check">
              <input type="checkbox" checked={enableSfx} onChange={e => { setEnableSfx(e.target.checked); markPreviewStale(); }} />
              🔊 Bật tiếng động hoạt hình (pop bong bóng, chuông từ mới, pháo giấy)
            </label>
            <label className="check">
              <input type="checkbox" checked={autoBgm && !bgmAssetId} onChange={e => { setAutoBgm(e.target.checked); if (e.target.checked) setBgmAssetId(""); markPreviewStale(); }} />
              🎶 Tự lồng nhạc nền nhẹ nhàng (tự nhỏ nhạc khi nhân vật nói)
            </label>
            <label className="check">
              <input type="checkbox" checked={burnSubs} onChange={e => setBurnSubs(e.target.checked)} />
              💬 Hiện phụ đề chạy bên dưới màn hình
            </label>
          </div>

          <div className="bgm-custom-row">
            <span className="muted">Nhạc nền MP3/WAV riêng (nếu muốn):</span>
            <select value={bgmAssetId} onChange={e => { setBgmAssetId(e.target.value); markPreviewStale(); }} style={{ maxWidth: 300, marginTop: 0 }}>
              <option value="">-- Dùng nhạc nền tự động --</option>
              {bgmAssets.map(a => (
                <option key={a.id} value={a.id}>{a.name || "Nhạc đã tải"} ({a.duration ? `${a.duration.toFixed(0)}s` : "WAV"})</option>
              ))}
            </select>
            <button type="button" onClick={() => bgmInput.current?.click()} disabled={submitting}>
              <UploadIcon /> Tải nhạc riêng
            </button>
          </div>

          <div className="preview-render-actions">
            <button
              type="button"
              className="preview-cta"
              onClick={handleBuildPreview}
              disabled={previewLoading || submitting || parsing}
            >
              <EyeOpenIcon />
              {previewLoading
                ? "Đang tạo sân khấu & thu giọng Xem Trước..."
                : previewData
                ? "🔄 Cập Nhật Lại Bản Xem Trước"
                : "👁️ Xem Trước Video Ngay (Trước Khi Render)"}
            </button>

            <button
              type="button"
              className="primary big-cta"
              onClick={handleRenderMp4}
              disabled={submitting || previewLoading || parsing || (Boolean(previewData) && previewStale) || (currentJob?.status === "running" && currentJob.id === activeJobId)}
            >
              <VideoIcon />
              {submitting
                ? "Đang bắt đầu xuất MP4..."
                : previewData
                ? "🎬 Đã Xem Ưng Ý → Xuất File Video MP4"
                : "🎬 Xuất Luôn File Video MP4"}
            </button>
          </div>

          {previewData && previewStale ? (
            <p className="stale-hint">
              ⚡ Kịch bản vừa thay đổi — bấm <strong>“Cập Nhật Lại Bản Xem Trước”</strong> để kiểm tra lại trước khi xuất MP4 nhé!
            </p>
          ) : null}

          {previewData ? (
            <div className="preview-stage-container">
              <div className="preview-stage-head">
                <strong>👁️ Màn Hình Duyệt Trước (Live Preview): {previewData.title}</strong>
                <span className="muted">Thời lượng: {previewData.duration.toFixed(1)}s · Kéo thanh trượt để tua từng giây</span>
              </div>
              <LiveShowPreview preview={previewData} showSubtitles={burnSubs} />
            </div>
          ) : null}
        </div>
      ) : null}

      {/* KẾT QUẢ RENDER MP4 */}
      <div ref={resultRef}>
        {currentJob ? (
          <div className="step-box result-box">
            <div className="job-heading">
              <VideoIcon />
              <div>
                <h2>{currentJob.projectTitle}</h2>
                <span className="muted">
                  {currentJob.status === "completed"
                    ? "Đã xuất MP4 hoàn tất! Tải về máy ngay bên dưới"
                    : currentJob.status === "failed"
                    ? "Có lỗi khi xuất MP4"
                    : currentJob.status === "cancelled"
                    ? "Đã dừng xuất MP4"
                    : "Đang kết xuất file MP4 chất lượng cao..."}
                </span>
              </div>
              <span className={`job-status ${currentJob.status}`}>{currentJob.status}</span>
            </div>

            {["queued", "running"].includes(currentJob.status) ? (
              <>
                <progress value={currentJob.progress} max="1" />
                <div className="job-meta">
                  <span>{currentJob.stage}</span>
                  <span>{Math.round(currentJob.progress * 100)}%</span>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      await api(`/jobs/${currentJob.id}/cancel`, "POST");
                      await onRefresh();
                    } catch (err) {
                      onError(err);
                    }
                  }}
                >
                  Dừng xuất MP4
                </button>
              </>
            ) : null}

            {currentJob.error ? <p className="error">{currentJob.error}</p> : null}

            {["failed", "cancelled", "interrupted"].includes(currentJob.status) ? (
              <button
                type="button"
                onClick={async () => {
                  try {
                    const retried = await api<Job>(`/jobs/${currentJob.id}/retry`, "POST");
                    setActiveJobId(retried.id);
                    await onRefresh();
                  } catch (err) {
                    onError(err);
                  }
                }}
              >
                <ReloadIcon /> Thử xuất lại MP4
              </button>
            ) : null}

            {currentJob.output ? (
              <div className="lesson-output">
                <video controls preload="metadata" src={fileUrl(currentJob.output.video)} />
                <div className="lesson-download-panel">
                  <h3>🎉 Video MP4 EUNO Đã Sẵn Sàng!</h3>
                  <p className="muted">
                    Thời lượng: <strong>{Number(currentJob.output.metadata.format.duration).toFixed(1)} giây</strong> · Full HD H.264 + AAC 48 kHz + Phụ đề.
                  </p>
                  <div className="button-row">
                    <a className="button primary" href={fileUrl(currentJob.output.video)} download={`${currentJob.projectTitle}.mp4`}>
                      <DownloadIcon /> Tải Video MP4 về máy
                    </a>
                    <a className="button" href={fileUrl(currentJob.output.srt)} download={`${currentJob.projectTitle}.srt`}>
                      Tải phụ đề (.SRT)
                    </a>
                    <a className="button" href={fileUrl(currentJob.output.audio)} download={`${currentJob.projectTitle}.wav`}>
                      Tải âm thanh (.WAV)
                    </a>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        ) : null}
      </div>

      <input
        ref={bgmInput}
        className="sr-only"
        type="file"
        accept=".mp3,.wav,.m4a,.ogg,audio/*"
        onChange={e => {
          const file = e.target.files?.[0];
          e.target.value = "";
          if (file) handleUploadBgm(file);
        }}
      />
    </section>
  );
}
