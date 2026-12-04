import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowDownIcon, ArrowLeftIcon, ArrowRightIcon, ArrowUpIcon, CheckIcon, CubeIcon,
  DownloadIcon, FileIcon, GearIcon, LayersIcon, MagicWandIcon, MixerHorizontalIcon,
  PlusIcon, ReloadIcon, TrackNextIcon, TrashIcon, UploadIcon, VideoIcon,
} from "@radix-ui/react-icons";
import { api, fileUrl, mascotPackUrl } from "./api";
import LessonStudio from "./LessonStudio";
import Preview from "./Preview";
import RigEditor from "./RigEditor";
import SettingsPanel from "./SettingsPanel";
import type { Asset, Character, Job, Project, Scene } from "./types";

type View = "lesson" | "editor" | "projects" | "characters" | "jobs" | "settings";
const actions = { idle: "Idle", talk: "Talk", wave: "Wave", point: "Point", nod: "Nod" };

export default function App() {
  const [view, setView] = useState<View>(() => window.location.hash === "#editor" ? "editor" : "lesson");
  const [projects, setProjects] = useState<Project[]>([]);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [project, setProject] = useState<Project | null>(null);
  const projectRef = useRef<Project | null>(null);
  projectRef.current = project;
  const [sceneIndex, setSceneIndex] = useState(0);
  const [rig, setRig] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [createOpen, setCreateOpen] = useState(false);
  const [prompt, setPrompt] = useState("Tạo video EUNO dạy mẫu câu tiếng Đức giao tiếp hằng ngày trong 30 giây, vui nhộn, dễ nhớ.");
  const [provider, setProvider] = useState("manual");
  const [characterId, setCharacterId] = useState("");
  const [duration, setDuration] = useState(30);
  const [ratio, setRatio] = useState("1080x1920");
  const [external, setExternal] = useState(false);
  const [language, setLanguage] = useState("vi-VN");
  const [dirty, setDirty] = useState(false);
  const [system, setSystem] = useState<{ cpu: string; ramGB: number; freeDiskGB: number; mode: string } | null>(null);
  const importInput = useRef<HTMLInputElement>(null);
  const audioInput = useRef<HTMLInputElement>(null);
  const onError = useCallback((value: unknown) => setError(value instanceof Error ? value.message : String(value)), []);

  const refresh = useCallback(async () => {
    const [ps, cs, as, js] = await Promise.all([
      api<Project[]>("/projects"), api<Character[]>("/characters"),
      api<Asset[]>("/assets"), api<Job[]>("/jobs"),
    ]);
    setProjects(ps); setCharacters(cs); setAssets(as); setJobs(js);
    if (!projectRef.current && ps.length) setProject(ps[0]);
    setCharacterId(previous => previous || cs[0]?.id || "");
  }, []);

  useEffect(() => {
    refresh().catch(onError).finally(() => setLoading(false));
    api<typeof system>("/system").then(setSystem).catch(onError);
  }, [refresh, onError]);

  useEffect(() => {
    const interval = window.setInterval(() => {
      api<Job[]>("/jobs").then(setJobs).catch(() => {});
    }, 2000);
    return () => window.clearInterval(interval);
  }, []);

  const perform = async (operation: () => Promise<void>) => {
    setBusy(true); setError(""); setMessage("");
    try { await operation(); } catch (err) { onError(err); } finally { setBusy(false); }
  };

  const character = characters.find(item => item.id === project?.characterId);
  const scene = project?.scenes[Math.min(sceneIndex, project.scenes.length - 1)];
  const latestRender = jobs.find(job => !dirty && job.project_id === project?.id &&
    job.projectRevision === project.revision && job.status === "completed" &&
    job.output?.scenes.some(item => item.id === scene?.id));
  const alignedScene = latestRender?.output?.scenes.find(item => item.id === scene?.id);
  const previewScene = useMemo(() => alignedScene && scene && alignedScene.dialogue === scene.dialogue
    ? { ...scene, duration: alignedScene.duration, captions: alignedScene.captions,
        audioDuration: alignedScene.audioDuration, envelope: alignedScene.envelope }
    : scene, [alignedScene, scene]);
  const sceneAudio = scene ? latestRender?.output?.audioPaths?.[scene.id] : undefined;
  const importedAudio = assets.find(item => item.id === scene?.audioAssetId);
  const total = project?.scenes.reduce((sum, item) => sum + item.duration, 0) ?? 0;

  const editProject = (patch: Partial<Project>) => {
    if (project) { setProject({ ...project, ...patch }); setDirty(true); }
  };
  const editScene = (patch: Partial<Scene>) => {
    if (!project || !scene) return;
    editProject({ scenes: project.scenes.map(item => item.id === scene.id ? { ...item, ...patch } : item) });
  };
  const save = async () => {
    if (!project) return null;
    const saved = await api<Project>(`/projects/${project.id}`, "PUT", project);
    setProject(saved); setDirty(false);
    setProjects(list => list.map(item => item.id === saved.id ? saved : item));
    setMessage("Đã lưu project trên máy.");
    return saved;
  };
  const exportVideo = (single = false) => perform(async () => {
    const saved = dirty ? await save() : project;
    if (!saved) return;
    await api<Job>(`/projects/${saved.id}/jobs`, "POST", { sceneId: single ? scene?.id : null });
    setJobs(await api<Job[]>("/jobs")); setView("jobs");
  });
  const selectProject = (value: Project) => {
    if (dirty && !window.confirm("Có thay đổi chưa lưu. Mở project khác?")) return;
    setProject(value); setSceneIndex(0); setDirty(false); setView("editor");
  };
  const addFixture = () => perform(async () => {
    const fixture = await api<{ project: Project }>("/fixtures", "POST");
    await refresh();
    if (fixture.project) { setProject(fixture.project); setSceneIndex(0); setView("editor"); setDirty(false); }
  });
  const moveScene = (direction: number) => {
    if (!project) return;
    const next = sceneIndex + direction;
    if (next < 0 || next >= project.scenes.length) return;
    const reordered = [...project.scenes];
    [reordered[sceneIndex], reordered[next]] = [reordered[next], reordered[sceneIndex]];
    editProject({ scenes: reordered }); setSceneIndex(next);
  };
  const previewCharacter = character;

  return <div className="studio">
    <header className="topbar">
      <a className="brand" href="/" onClick={e => { e.preventDefault(); setView("lesson"); }}>
        <span className="brand-mark euno-mark">
          <img src={mascotPackUrl("EUNO_Happy_1.png")} alt="EUNO" />
        </span>
        <span>EUNO<span className="brand-light"> Studio</span></span>
        <span className="version">EUES · TELCROOM</span>
      </a>
      <div className="project-heading">{view === "lesson" ? "Xưởng Phim Hoạt Hình Học Tiếng Đức Cùng EUNO" : (project?.title ?? "Trình dựng cảnh nâng cao")}{dirty ? <span className="unsaved" title="Chưa lưu" /> : null}</div>
      <div className="top-actions">
        <button className={view === "lesson" ? "lesson-shortcut active" : "lesson-shortcut"} onClick={() => setView("lesson")} disabled={busy}>⚡ Xưởng Phim EUNO</button>
        {view === "editor" ? <>
          <button onClick={() => perform(async () => { await save(); })} disabled={!project || busy}><CheckIcon /> Lưu</button>
          <button onClick={() => setCreateOpen(true)} disabled={busy}><MagicWandIcon /> Tạo video</button>
          <button className="primary" onClick={() => exportVideo()} disabled={!project || busy}><DownloadIcon /> Xuất MP4</button>
        </> : (
          <button onClick={() => setCreateOpen(true)} disabled={busy}><MagicWandIcon /> Tạo video</button>
        )}
      </div>
    </header>
    <nav className="rail" aria-label="Điều hướng">
      {([
        ["lesson", MagicWandIcon, "Xưởng EUNO"],
        ["editor", VideoIcon, "Editor"], ["projects", FileIcon, "Dự án"],
        ["characters", CubeIcon, "Nhân vật"], ["jobs", LayersIcon, "Render"],
      ] as const).map(([id, Icon, title]) => <button key={id} className={view === id ? "active" : ""}
        aria-current={view === id ? "page" : undefined} onClick={() => setView(id)}><Icon /><span>{title}</span></button>)}
      <div className="rail-spacer" />
      <button className={view === "settings" ? "active" : ""} onClick={() => setView("settings")}><GearIcon /><span>Cấu hình</span></button>
      <span className="local-indicator" title="Chạy trực tiếp trên máy"><i /> EUES</span>
    </nav>
    <main className="workspace">
      {error ? <div className="banner error" role="alert"><span>{error}</span><button onClick={() => setError("")}>Đóng</button></div> : null}
      {message ? <div className="banner success" role="status">{message}<button onClick={() => setMessage("")}>Đóng</button></div> : null}
      {loading ? <div className="empty"><div className="loading-bar" /><h2>Đang mở workspace…</h2></div> : null}
      {!loading && view === "lesson" ? (
        <LessonStudio
          characters={characters}
          assets={assets}
          jobs={jobs}
          onRefresh={refresh}
          onError={onError}
          onMessage={setMessage}
        />
      ) : null}
      {!loading && view === "editor" && (!project || !character || !scene) ? <div className="empty">
        <span className="empty-symbol"><img src={mascotPackUrl("EUNO_Ger_1.png")} alt="EUNO" style={{ width: 72, height: 72, objectFit: "contain" }} /></span>
        <p className="eyebrow">EUES · TELCROOM · CHẤM PHÁ BỨT PHÁ</p><h1>Trình dựng cảnh EUNO nâng cao</h1>
        <p>Để dán kịch bản đối đáp đa nhân vật và xem trước video ngay lập tức,<br />bạn hãy dùng <strong>Xưởng Phim EUNO</strong> nhé.</p>
        <div className="button-row">
          <button className="primary" onClick={() => setView("lesson")}><MagicWandIcon /> Mở Xưởng Phim EUNO (Khuyên dùng)</button>
          <button onClick={() => importInput.current?.click()}><UploadIcon /> Tải thêm ảnh nhân vật</button>
        </div>
      </div> : null}
      {!loading && view === "editor" && project && character && scene && previewScene && previewCharacter ?
        <div className="editor">
          <aside className="scene-panel">
            <div className="panel-heading"><h2>Storyboard</h2><span>{project.scenes.length} cảnh</span></div>
            <p className="panel-subtitle">{project.isDemo ? "Fixture offline · không phải AI" : project.language + " · Project local"}</p>
            <div className="scene-list">
              {project.scenes.map((item, index) => <button key={item.id}
                className={`scene-card ${sceneIndex === index ? "selected" : ""}`} onClick={() => { setSceneIndex(index); setRig(false); }}>
                <div className="scene-thumb" style={{ backgroundColor: item.background }}>
                  <span className="scene-number">{String(index + 1).padStart(2, "0")}</span>
                  <img src={fileUrl(assets.find(asset => asset.id === character.layers.find(layer => layer.role === "head")?.assetId)?.path ??
                    assets.find(asset => asset.id === character.layers[0].assetId)?.path ?? "")} alt="" />
                  <span className="scene-action">{item.action}</span>
                </div>
                <div className="scene-card-caption"><strong>{item.title}</strong><span>{item.duration.toFixed(1)}s</span></div>
                <p>{item.dialogue}</p>
              </button>)}
            </div>
            <div className="scene-controls">
              <button aria-label="Cảnh lên" onClick={() => moveScene(-1)} disabled={sceneIndex === 0}><ArrowUpIcon /></button>
              <button aria-label="Cảnh xuống" onClick={() => moveScene(1)} disabled={sceneIndex === project.scenes.length - 1}><ArrowDownIcon /></button>
              <button aria-label="Nhân đôi cảnh" onClick={() => {
                const copy = { ...scene, id: crypto.randomUUID().replaceAll("-", ""), title: scene.title + " · copy" };
                const list = [...project.scenes]; list.splice(sceneIndex + 1, 0, copy); editProject({ scenes: list });
              }}><PlusIcon /></button>
              <button aria-label="Xóa cảnh" disabled={project.scenes.length === 1} onClick={() => {
                editProject({ scenes: project.scenes.filter(item => item.id !== scene.id) });
                setSceneIndex(Math.max(0, sceneIndex - 1));
              }}><TrashIcon /></button>
            </div>
          </aside>
          <section className="stage">
            <div className="stage-heading"><span><span className="status-dot" /> PROGRAMMATIC 2D</span>
              <span>{character.name.split(" — ")[0]} <span className="muted">/</span> Cảnh {sceneIndex + 1}</span>
              <button onClick={() => setRig(!rig)}><MixerHorizontalIcon /> {rig ? "Thuộc tính cảnh" : "Chỉnh rig"}</button>
            </div>
            <Preview project={project} scene={previewScene} character={previewCharacter} assets={assets}
              audioUrl={sceneAudio ? fileUrl(sceneAudio) : importedAudio ? fileUrl(importedAudio.path) : undefined} />
          </section>
          <aside className="inspector">
            <div className="panel-heading"><h2>{rig ? "Character rig" : "Thuộc tính cảnh"}</h2><MixerHorizontalIcon /></div>
            <div className="inspector-scroll">
              {rig ? <RigEditor character={character} assets={assets} onChange={value =>
                setCharacters(list => list.map(item => item.id === value.id ? value : item))}
                onSave={() => perform(async () => {
                  await api(`/characters/${character.id}`, "PUT", character);
                  setMessage("Đã lưu rig. Các render sau dùng rig mới.");
                })} /> : <>
                <div className="inspector-section">
                  <label>Tên cảnh<input value={scene.title} onChange={e => editScene({ title: e.target.value })} /></label>
                  <label>Lời thoại<textarea rows={4} value={scene.dialogue} onChange={e => editScene({ dialogue: e.target.value, captions: [], envelope: [], audioDuration: 0 })} /></label>
                  <div className="form-grid">
                    <label>Thời lượng (s)<input type="number" min=".5" max="180" step=".01" value={scene.duration}
                      onChange={e => e.target.value && editScene({ duration: Number(e.target.value) })} /></label>
                    <label>Chuyển động<select value={scene.action} onChange={e => editScene({ action: e.target.value })}>
                      {Object.entries(actions).map(([key, label]) => <option key={key} value={key}
                        disabled={["wave", "point"].includes(key) && !character.layers.some(layer => layer.role === "arm")}>{label}</option>)}
                    </select></label>
                  </div>
                  <label className="color-field">Nền cảnh<input aria-label="Màu nền" type="color" value={scene.background} onChange={e => editScene({ background: e.target.value })} /><code>{scene.background}</code></label>
                  <label>Camera<select value={scene.camera} onChange={e => editScene({ camera: e.target.value })}>
                    <option value="static">Static shot</option><option value="slow_zoom_in">Slow zoom in</option>
                  </select></label>
                  <div className="form-grid">
                    <label>Vị trí X<input type="number" step=".05" value={scene.characterX} onChange={e => e.target.value && editScene({ characterX: Number(e.target.value) })} /></label>
                    <label>Vị trí Y<input type="number" step=".05" value={scene.characterY} onChange={e => e.target.value && editScene({ characterY: Number(e.target.value) })} /></label>
                    <label>Scale<input type="number" step=".05" value={scene.characterScale} onChange={e => e.target.value && editScene({ characterScale: Number(e.target.value) })} /></label>
                    <label>Fade (s)<input type="number" step=".05" min="0" max="2" value={scene.transition} onChange={e => e.target.value && editScene({ transition: Number(e.target.value) })} /></label>
                  </div>
                </div>
                <div className="inspector-section">
                  <h3>Voice & timing</h3>
                  <label>Provider<select value={project.voice.provider} onChange={e => editProject({
                    voice: {
                      ...project.voice,
                      provider: e.target.value,
                      voice: e.target.value === "openai"
                        ? "coral"
                        : e.target.value === "piper"
                        ? "de_DE-thorsten-medium"
                        : e.target.value === "vieneu"
                        ? "default"
                        : "vi-VN-HoaiMyNeural",
                    },
                  })}>
                    {project.isDemo ? <option value="demo">Fixture · âm tổng hợp, không phải lời nói</option> : null}
                    <option value="vieneu">VieNeu-TTS · Tiếng Việt (offline trên máy)</option>
                    <option value="piper">Piper TTS · Tiếng Đức (offline trên máy)</option>
                    <option value="import">Import WAV · local</option>
                    <option value="edge">Edge TTS · online, tùy chọn</option>
                    <option value="openai">OpenAI TTS · tính phí</option>
                  </select></label>
                  {["openai", "edge", "piper"].includes(project.voice.provider) ? <>
                    <label>Voice ID<input value={project.voice.voice} onChange={e => editProject({ voice: { ...project.voice, voice: e.target.value } })} /></label>
                    <label>Tốc độ<input type="number" min=".5" max="2" step=".1" value={project.voice.rate}
                      onChange={e => e.target.value && editProject({ voice: { ...project.voice, rate: Number(e.target.value) } })} /></label>
                  </> : null}
                  {project.voice.provider === "import" ? <button onClick={() => audioInput.current?.click()}><UploadIcon /> {scene.audioAssetId ? "Thay WAV của cảnh" : "Import WAV cho cảnh"}</button> : null}
                  <label className="check"><input type="checkbox" checked={project.allowExternal} onChange={e => editProject({ allowExternal: e.target.checked })} />
                    Cho phép gửi lời thoại đến provider online (có thể tính phí)
                  </label>
                  {previewScene.envelope.length ? <div className="waveform" title="Biên độ audio đo thực tế">
                    {Array.from({ length: 64 }, (_, i) => <i key={i} style={{ height: `${Math.max(4, (previewScene.envelope[Math.floor(i / 64 * previewScene.envelope.length)] ?? 0) * 100)}%` }} />)}
                  </div> : null}
                  <p className="hint">Khẩu hình dựa trên năng lượng audio. Phụ đề chia theo thời lượng giọng đọc, chưa phải căn chỉnh từng từ.</p>
                </div>
                <div className="inspector-section">
                  <h3>Project</h3>
                  <label>Tên project<input value={project.title} onChange={e => editProject({ title: e.target.value })} /></label>
                  <label>Khung hình<select value={`${project.width}x${project.height}`} onChange={e => {
                    const [width, height] = e.target.value.split("x").map(Number); editProject({ width, height });
                  }}>
                    {["360x640", "720x1280", "1080x1920", "1920x1080", "1080x1080", "1080x1350"].map(value => <option key={value}>{value}</option>)}
                  </select></label>
                  <label>FPS<select value={project.fps} onChange={e => editProject({ fps: Number(e.target.value) })}>
                    {[24, 25, 30, 60].map(value => <option key={value}>{value}</option>)}
                  </select></label>
                  <button onClick={() => exportVideo(true)} disabled={busy}><ReloadIcon /> Render lại cảnh này</button>
                  <button onClick={() => perform(async () => {
                    const value = await api<Project>(`/projects/${project.id}/undo`, "POST");
                    setProject(value); setDirty(false); setSceneIndex(0); setMessage("Đã hoàn tác lần lưu gần nhất.");
                  })} disabled={busy}><ArrowLeftIcon /> Hoàn tác lần lưu</button>
                </div>
              </>}
            </div>
          </aside>
          <section className="timeline">
            <div className="timeline-heading"><strong><TrackNextIcon /> Scene timeline</strong><span>{project.scenes.length} scenes · {total.toFixed(1)}s</span><span className="muted">Chọn cảnh để chỉnh sửa · frame seeking trong preview</span></div>
            <div className="timeline-ruler"><span>00:00</span><span>{(total / 3).toFixed(1)}s</span><span>{(total * 2 / 3).toFixed(1)}s</span><span>{total.toFixed(1)}s</span></div>
            <div className="track"><span className="track-label"><CubeIcon /> Character</span><div className="track-clips">
              {project.scenes.map((item, i) => <button key={item.id} style={{ flex: item.duration }}
                className={`clip character-clip ${i === sceneIndex ? "selected" : ""}`} onClick={() => setSceneIndex(i)}>{String(i + 1).padStart(2, "0")} · {item.action}</button>)}
            </div></div>
            <div className="track"><span className="track-label"><VideoIcon /> Background</span><div className="track-clips">
              {project.scenes.map((item, i) => <button key={item.id} className="clip background-clip"
                style={{ flex: item.duration, borderLeftColor: item.background }} onClick={() => setSceneIndex(i)}>{item.background}</button>)}
            </div></div>
            <div className="track"><span className="track-label">Aa &nbsp; Captions / voice</span><div className="track-clips">
              {project.scenes.map((item, i) => <button key={item.id} className="clip voice-clip" style={{ flex: item.duration }}
                onClick={() => setSceneIndex(i)}>{item.dialogue || "Không lời thoại"}</button>)}
            </div></div>
          </section>
        </div> : null}
      {!loading && view === "projects" ? <section className="panel-page">
        <div className="page-heading"><div><p className="eyebrow">WORKSPACE</p><h1>Dự án của bạn</h1></div><button className="primary" onClick={() => setCreateOpen(true)}><PlusIcon /> Dự án mới</button></div>
        {!projects.length ? <p className="notice">Chưa có project. Import mascot hoặc thử fixture offline để bắt đầu.</p> : null}
        <div className="project-grid">{projects.map(item => <button className="project-tile" key={item.id} onClick={() => selectProject(item)}>
          <div className="project-art" style={{ backgroundColor: item.scenes[0].background }}><VideoIcon /><span>{item.width}:{item.height}</span></div>
          <strong>{item.title}</strong><span>{item.scenes.length} cảnh · revision {item.revision}{item.isDemo ? " · FIXTURE" : ""}</span>
        </button>)}</div>
      </section> : null}
      {!loading && view === "characters" ? <section className="panel-page">
        <div className="page-heading"><div><p className="eyebrow">BỘ NHẬN DIỆN NHÂN VẬT EUES</p><h1>Thư viện Mascot EUNO</h1></div><button className="primary" onClick={() => importInput.current?.click()}><UploadIcon /> Tải thêm ảnh nhân vật</button></div>
        <p className="muted">PNG, JPG, WebP · tối đa 20 MB. Toàn bộ 50+ biểu cảm của EUNO trong thư mục <code>mascot/</code> đã có sẵn trong Xưởng Phim EUNO.</p>
        <div className="character-grid">{characters.map(item => <article className="character-tile" key={item.id}>
          <div className="character-art"><img alt={item.name} src={fileUrl(assets.find(asset => asset.id === (item.layers.find(layer => layer.role === "head") ?? item.layers[0]).assetId)?.path ?? "")} /></div>
          <h2>{item.name}</h2><p>{item.layers.length} layers · {item.approved ? "Đã duyệt" : "Cần duyệt"}</p>
          <button onClick={() => setView("lesson")}>Đưa vào Xưởng Phim EUNO <ArrowRightIcon /></button>
        </article>)}</div>
      </section> : null}
      {!loading && view === "jobs" ? <section className="panel-page render-page">
        <div className="page-heading"><div><p className="eyebrow">LOCAL PRODUCTION</p><h1>Hàng đợi render</h1></div><span className="chip">1 CPU worker · scene cache</span></div>
        {!jobs.length ? <div className="notice">Chưa có job. Mở một project và chọn Xuất MP4.</div> : null}
        {jobs.map(job => <article key={job.id} className="job">
          <div className="job-heading"><VideoIcon /><div><h2>{job.projectTitle}</h2><span className="muted">{job.id.slice(0, 12)} · revision {job.projectRevision}{job.sceneId ? " · một cảnh" : " · toàn bộ project"}</span></div><span className={`job-status ${job.status}`}>{job.status}</span></div>
          <progress value={job.progress} max="1" /><div className="job-meta"><span>{job.stage}</span><span>{Math.round(job.progress * 100)}%</span></div>
          {job.error ? <p className="error">{job.error}</p> : null}
          <div className="button-row">
            {["queued", "running"].includes(job.status) ? <button onClick={() => perform(async () => {
              await api(`/jobs/${job.id}/cancel`, "POST"); setJobs(await api<Job[]>("/jobs"));
            })}>Hủy job</button> : null}
            {["failed", "cancelled", "interrupted"].includes(job.status) ? <button onClick={() => perform(async () => {
              await api(`/jobs/${job.id}/retry`, "POST"); setJobs(await api<Job[]>("/jobs"));
            })}><ReloadIcon /> Thử lại / tiếp tục từ cache</button> : null}
            {job.output ? <>
              <a className="button primary" href={fileUrl(job.output.video)} download><DownloadIcon /> MP4</a>
              <a className="button" href={fileUrl(job.output.audio)} download>WAV</a>
              <a className="button" href={fileUrl(job.output.srt)} download>SRT</a>
              <a className="button" href={fileUrl(job.output.vtt)} download>VTT</a>
              <span className="muted">{Number(job.output.metadata.format.duration).toFixed(2)}s · H.264 / AAC</span>
            </> : null}
          </div>
          {job.output ? <video controls preload="metadata" src={fileUrl(job.output.video)} aria-label="Video đã xuất" /> : null}
        </article>)}
      </section> : null}
      {view === "settings" ? <SettingsPanel onError={onError} /> : null}
    </main>
    <footer className="statusbar"><span><i className="status-dot" /> {system ? `EUNO STUDIO · ${system.ramGB} GB RAM · ${system.freeDiskGB} GB trống` : "Đang kiểm tra hệ thống…"}</span><span>HyperFrames + FFmpeg + VieNeu & Piper · {busy ? "Đang xử lý…" : "Sẵn sàng"}</span></footer>
    <input ref={importInput} className="sr-only" type="file" accept="image/png,image/jpeg,image/webp" aria-label="Chọn ảnh mascot" onChange={event => {
      const file = event.target.files?.[0]; event.target.value = ""; if (!file) return;
      perform(async () => {
        const form = new FormData(); form.append("file", file); form.append("name", file.name.replace(/\.[^.]+$/, ""));
        const value = await api<Character>("/characters", "POST", form);
        await refresh(); setCharacterId(value.id); setView("characters");
        setMessage("Đã import ảnh gốc. Tạo project, chỉnh rig rồi xác nhận duyệt trước khi render.");
      });
    }} />
    <input ref={audioInput} className="sr-only" type="file" accept=".wav,audio/wav" aria-label="Chọn WAV cho cảnh" onChange={event => {
      const file = event.target.files?.[0]; event.target.value = ""; if (!file) return;
      perform(async () => {
        const form = new FormData(); form.append("file", file);
        const asset = await api<Asset>("/audio", "POST", form);
        setAssets(list => [...list, asset]); editScene({ audioAssetId: asset.id }); setMessage("Đã import WAV. Lưu và render để phân tích khẩu hình.");
      });
    }} />
    {createOpen ? <div className="modal-backdrop"><section role="dialog" aria-modal="true" aria-labelledby="create-title" className="create-modal">
      <div className="page-heading"><div><p className="eyebrow">NEW PRODUCTION</p><h1 id="create-title">Từ ý tưởng đến chuyển động.</h1></div><button onClick={() => setCreateOpen(false)}>Đóng</button></div>
      <form onSubmit={event => { event.preventDefault(); perform(async () => {
        const [width, height] = ratio.split("x").map(Number);
        const value = await api<Project>("/plans", "POST", {
          prompt, provider, characterId, targetDuration: duration, language, width, height, allowExternal: external,
        });
        setProject(value); setSceneIndex(0); setDirty(false); setCreateOpen(false); setView("editor"); await refresh();
      }); }}>
        <label>Nhân vật<select value={characterId} onChange={e => setCharacterId(e.target.value)} required>
          <option value="">Chọn nhân vật…</option>{characters.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select></label>
        <label>{provider === "manual" ? "Kịch bản nhập tay (mỗi dòng một cảnh, đọc nguyên văn)" : "Prompt / ý tưởng"}
          <textarea rows={4} value={prompt} onChange={e => setPrompt(e.target.value)} required /></label>
        <div className="form-grid">
          <label>AI Director<select value={provider} onChange={e => setProvider(e.target.value)}>
            <option value="demo">Fixture cố định · không phải AI</option><option value="manual">Nhập kịch bản · không AI, offline</option><option value="openai">OpenAI API</option>
            <option value="gemini">Google Gemini API</option><option value="ollama">Ollama · local</option>
          </select></label>
          <label>Ngôn ngữ thoại<select value={language} onChange={e => setLanguage(e.target.value)}>
            <option value="vi-VN">Tiếng Việt</option><option value="en-US">English</option><option value="de-DE">Deutsch</option>
          </select></label>
          <label>Thời lượng mục tiêu (s)<input type="number" value={duration} min="3" max="180" onChange={e => setDuration(Number(e.target.value))} /></label>
          <label>Tỷ lệ / độ phân giải<select value={ratio} onChange={e => setRatio(e.target.value)}>
            <option value="1080x1920">9:16 · 1080p</option><option value="1920x1080">16:9 · 1080p</option>
            <option value="1080x1080">1:1 · 1080p</option><option value="1080x1350">4:5 · 1080p</option>
            <option value="360x640">9:16 · test nhanh</option>
          </select></label>
        </div>
        <label className="check"><input type="checkbox" checked={external} onChange={e => setExternal(e.target.checked)} />
          Cho phép gửi prompt/lời thoại đến provider đã chọn. OpenAI/Gemini API có thể tính phí; ảnh mascot vẫn ở local.
        </label>
        <p className="notice">{provider === "demo"
          ? "Chế độ fixture tạo 3 cảnh theo kịch bản cố định và âm tổng hợp. Không được xem là nội dung AI hay bản nghiệm thu EAUT."
          : provider === "manual"
          ? "Không gọi AI. Mỗi dòng là một cảnh và được dùng nguyên văn làm lời thoại. Import WAV để làm video hoàn toàn offline."
          : "Tạo storyboard trước để bạn duyệt. Chọn TTS hoặc import WAV trong editor, sau đó mới Xuất MP4."}</p>
        <button className="primary" disabled={!characterId || busy || (["openai", "gemini"].includes(provider) && !external)}><MagicWandIcon /> {busy ? "Đang tạo…" : "Tạo storyboard"}</button>
        {error ? <p className="error" role="alert">{error}</p> : null}
      </form>
    </section></div> : null}
  </div>;
}
