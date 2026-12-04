import { useEffect, useState } from "react";
import { api } from "./api";
import type { Settings } from "./types";

export default function SettingsPanel({ onError }: { onError: (error: unknown) => void }) {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [keys, setKeys] = useState({ openaiKey: "", geminiKey: "" });
  const [saved, setSaved] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => { api<Settings>("/settings").then(setSettings).catch(onError); }, [onError]);
  if (!settings) return <div className="panel-page">Đang tải cấu hình…</div>;
  const update = (field: keyof Settings, value: string) => setSettings({ ...settings, [field]: value });
  return <section className="panel-page settings-page">
    <p className="eyebrow">LOCAL CONFIGURATION</p>
    <h1>Cấu hình studio</h1>
    <p className="muted">API key được lưu trong credential store của hệ điều hành, không lưu trong project hay trả về trình duyệt.</p>
    <form onSubmit={async event => {
      event.preventDefault(); setBusy(true); setSaved(false);
      try {
        const { hasOpenaiKey, hasGeminiKey, ...config } = settings;
        const result = await api<Settings>("/settings", "PUT", {
          ...config,
          ...(keys.openaiKey ? { openaiKey: keys.openaiKey } : {}),
          ...(keys.geminiKey ? { geminiKey: keys.geminiKey } : {}),
        });
        setSettings(result); setKeys({ openaiKey: "", geminiKey: "" }); setSaved(true);
      } catch (error) { onError(error); } finally { setBusy(false); }
    }}>
      <div className="form-grid">
        <label>OpenAI API key <span>{settings.hasOpenaiKey ? "Đã cấu hình" : "Chưa cấu hình"}</span>
          <input type="password" autoComplete="off" value={keys.openaiKey}
            placeholder="Giữ nguyên nếu để trống" onChange={e => setKeys({ ...keys, openaiKey: e.target.value })} />
        </label>
        <label>OpenAI / S2A Base URL
          <input value={settings.openaiBaseUrl} onChange={e => update("openaiBaseUrl", e.target.value)} />
        </label>
        <label>OpenAI model
          <input value={settings.openaiModel} onChange={e => update("openaiModel", e.target.value)} />
        </label>
        <label>Model tạo ảnh nền (Images API)
          <input
            aria-label="Model tạo ảnh nền (Images API)"
            value={settings.openaiImageModel} maxLength={120}
            onChange={e => update("openaiImageModel", e.target.value)}
          />
          <span>Dùng riêng cho ảnh nền, không thay model viết kịch bản. Lưu cấu hình không tạo ảnh hay bật quyền gửi dữ liệu.</span>
        </label>
        <label>Gemini API key <span>{settings.hasGeminiKey ? "Đã cấu hình" : "Chưa cấu hình"}</span>
          <input type="password" autoComplete="off" value={keys.geminiKey}
            placeholder="Giữ nguyên nếu để trống" onChange={e => setKeys({ ...keys, geminiKey: e.target.value })} />
        </label>
        <label>Gemini model
          <input value={settings.geminiModel} onChange={e => update("geminiModel", e.target.value)} />
        </label>
        <label>Ollama endpoint
          <input value={settings.ollamaEndpoint} onChange={e => update("ollamaEndpoint", e.target.value)} />
        </label>
        <label>Ollama model
          <input value={settings.ollamaModel} onChange={e => update("ollamaModel", e.target.value)} />
        </label>
      </div>
      <p className="notice">ChatGPT Plus / Gemini Pro không bao gồm API miễn phí. Lệnh gọi AI và TTS online chỉ chạy khi bạn bật quyền gửi dữ liệu trong project. Chưa có cơ chế chặn chi tiêu theo tiền tệ.</p>
      <button className="primary" disabled={busy}>{busy ? "Đang lưu…" : "Lưu cấu hình"}</button>
      {saved ? <span className="success" role="status">Đã lưu an toàn.</span> : null}
    </form>
  </section>;
}
