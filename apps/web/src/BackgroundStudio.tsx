import { useEffect, useId, useRef, useState } from "react";
import { api, fileUrl } from "./api";
import type { Asset, BackgroundScene, DialogueTurn, Settings } from "./types";

interface Props {
  scenes: BackgroundScene[];
  turns: DialogueTurn[];
  assets: Asset[];
  aspectRatio: "9:16" | "16:9";
  onChange: (id: string, patch: Partial<BackgroundScene>) => void;
  onAdd: () => void;
  onRefresh: () => Promise<void>;
  onError: (error: unknown) => void;
}

interface ModelCatalog {
  models: { id: string; verified: boolean }[];
  note: string;
}

export default function BackgroundStudio({
  scenes, turns, assets, aspectRatio, onChange, onAdd, onRefresh, onError,
}: Props) {
  const [allowExternal, setAllowExternal] = useState(false);
  const [configuredModel, setConfiguredModel] = useState("");
  const [modelOverride, setModelOverride] = useState<string | null>(null);
  const model = modelOverride ?? configuredModel;
  const [catalog, setCatalog] = useState<ModelCatalog | null>(null);
  const [checking, setChecking] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const alive = useRef(true);
  const modelListId = useId();
  const backgroundAssets = assets.filter(asset => asset.source === "background-upload" || asset.source === "background-ai");
  useEffect(() => {
    alive.current = true;
    return () => { alive.current = false; };
  }, []);
  useEffect(() => {
    let cancelled = false;
    api<Settings>("/settings").then(settings => {
      if (!cancelled) setConfiguredModel(settings.openaiImageModel || "");
    }).catch(error => {
      if (!cancelled) onError(error);
    });
    return () => { cancelled = true; };
  }, [onError]);

  const discover = async () => {
    setChecking(true);
    setNotice("");
    try {
      const result = await api<ModelCatalog>("/backgrounds/models", "POST", { allowExternal });
      if (!alive.current) return;
      setCatalog(result);
      setNotice(result.models.length
        ? `Tìm thấy ${result.models.length} model ứng viên. Chưa gửi yêu cầu tạo ảnh.`
        : "API không liệt kê model ảnh. Bạn có thể nhập model được nhà cung cấp xác nhận hỗ trợ Images API.");
    } catch (error) {
      if (alive.current) {
        setNotice("Chưa kiểm tra được danh sách model. Không có ảnh nào được tạo hay tự thay thế.");
        onError(error);
      }
    } finally {
      if (alive.current) setChecking(false);
    }
  };

  const upload = async (scene: BackgroundScene, input: HTMLInputElement) => {
    const file = input.files?.[0];
    if (!file) return;
    setBusyId(scene.id);
    try {
      const form = new FormData();
      form.append("file", file);
      const asset = await api<Asset>("/backgrounds", "POST", form);
      if (!alive.current) return;
      onChange(scene.id, { mode: "image", assetId: asset.id });
      await onRefresh();
    } catch (error) {
      if (alive.current) onError(error);
    } finally {
      input.value = "";
      if (alive.current) setBusyId(null);
    }
  };

  const generate = async (scene: BackgroundScene) => {
    setBusyId(scene.id);
    setNotice("");
    try {
      const asset = await api<Asset>("/backgrounds/generations", "POST", {
        description: scene.description.trim(), model: model.trim(), aspectRatio, allowExternal,
      });
      if (!alive.current) return;
      onChange(scene.id, { mode: "image", assetId: asset.id });
      setNotice(`Đã lưu ảnh cho “${scene.name}”. Preview/MP4 dùng lại ảnh này, không tự tạo thêm.`);
      await onRefresh();
    } catch (error) {
      if (alive.current) {
        setNotice("Chưa tạo được ảnh. Giữ nguyên nền hiện tại; không tự gửi lại yêu cầu có thể tính phí.");
        onError(error);
      }
    } finally {
      if (alive.current) setBusyId(null);
    }
  };

  return (
    <section className="background-studio" aria-label="Khung cảnh theo kịch bản">
      <div className="background-heading">
        <div>
          <h3>Khung cảnh theo kịch bản · {scenes.length} cảnh</h3>
          <p className="muted">Địa điểm không giới hạn. Dùng ảnh của bạn hoặc tạo một ảnh AI cho từng cảnh; chỉ chuyển nền khi đổi cảnh.</p>
        </div>
        <button type="button" onClick={onAdd} disabled={scenes.length >= 20 || Boolean(busyId)}>
          + Thêm bối cảnh
        </button>
      </div>
      <details className="background-ai-settings">
        <summary>AI tạo ảnh nền · Model & quyền kết nối</summary>
        <p className="muted">
          Dùng API và key trong Cấu hình. Model phải hỗ trợ <code>/images/generations</code> và ảnh base64;
          model đọc ảnh hoặc model chat chưa chắc tạo được ảnh.
        </p>
        <label className="check">
          <input
            type="checkbox" checked={allowExternal} disabled={Boolean(busyId) || checking}
            onChange={event => setAllowExternal(event.target.checked)}
          />
          Cho phép gửi mô tả cảnh tới API ảnh; tạo ảnh có thể tính phí
        </label>
        <div className="background-model-row">
          <label>
            Model tạo ảnh
            <input
              aria-label="Model tạo ảnh"
              value={model} list={modelListId} maxLength={120}
              disabled={Boolean(busyId)} placeholder="Nhập ID model được API của bạn hỗ trợ"
              onChange={event => setModelOverride(event.target.value)}
            />
            <datalist id={modelListId}>
              {catalog?.models.map(item => <option key={item.id} value={item.id} />)}
            </datalist>
          </label>
          <button type="button" onClick={discover} disabled={!allowExternal || checking || Boolean(busyId)}>
            {checking ? "Đang kiểm tra model…" : "Kiểm tra model (không tạo ảnh)"}
          </button>
        </div>
        {catalog ? <p className="muted">{catalog.note}</p> : null}
        {configuredModel ? (
          <p className="muted">Mặc định đã lưu: <code>{configuredModel}</code>. Đổi mặc định tại Cấu hình; nhập ở đây chỉ áp dụng cho lần làm việc này.</p>
        ) : null}
        <p className="muted">Mỗi lần bấm chỉ tạo 1 ảnh. Cùng model/mô tả/tỷ lệ sẽ dùng lại ảnh đã lưu.</p>
      </details>
      {notice ? <p className="background-notice" role="status">{notice}</p> : null}
      <div className="background-scene-list">
        {scenes.map((scene, index) => {
          const asset = backgroundAssets.find(item => item.id === scene.assetId);
          const turnNumbers = turns.flatMap((turn, turnIndex) => turn.backgroundId === scene.id ? [turnIndex + 1] : []);
          return (
            <article key={scene.id} className="background-scene">
              <div className="background-thumbnail">
                {scene.mode === "image" && asset ? (
                  <img src={fileUrl(asset.path)} alt={`Nền ${scene.name}`} />
                ) : (
                  <span>Nền mẫu dự phòng<br />Chưa dùng ảnh riêng</span>
                )}
              </div>
              <div className="background-scene-fields">
                <label>
                  Tên bối cảnh {index + 1}
                  <input
                    value={scene.name} maxLength={120} disabled={Boolean(busyId)}
                    onChange={event => onChange(scene.id, { name: event.target.value })}
                  />
                </label>
                <label>
                  Mô tả ảnh nền {index + 1}
                  <textarea
                    rows={3} maxLength={2000} value={scene.description} disabled={Boolean(busyId)}
                    onChange={event => onChange(scene.id, { description: event.target.value })}
                    placeholder="Ví dụ: Quầy vé sân bay Berlin buổi sáng, cửa kính lớn, phong cách hoạt hình, không có người hay chữ…"
                  />
                </label>
                <span className="muted">Lượt thoại: {turnNumbers.length ? turnNumbers.join(", ") : "chọn ở từng lượt thoại bên dưới"}</span>
                <div className="background-source-row">
                  <label className="background-upload">
                    Tải ảnh nền {index + 1} · PNG/JPG/WebP
                    <input
                      type="file" accept="image/png,image/jpeg,image/webp" disabled={Boolean(busyId)}
                      onChange={event => void upload(scene, event.currentTarget)}
                    />
                  </label>
                  <button
                    type="button" onClick={() => void generate(scene)}
                    disabled={!allowExternal || !model.trim() || !scene.description.trim() || Boolean(busyId)}
                  >
                    {busyId === scene.id ? "Đang xử lý ảnh…" : `AI tạo ảnh cho cảnh ${index + 1}`}
                  </button>
                </div>
                <label>
                  Ảnh đã lưu cho cảnh {index + 1}
                  <select
                    aria-label={`Ảnh đã lưu cho cảnh ${index + 1}`}
                    disabled={Boolean(busyId)} value={scene.mode === "image" ? scene.assetId ?? "" : ""}
                    onChange={event => onChange(scene.id, {
                      assetId: event.target.value || null, mode: event.target.value ? "image" : "template",
                    })}
                  >
                    <option value="">Dùng nền mẫu dự phòng (không phải ảnh AI)</option>
                    {backgroundAssets.map(item => (
                      <option key={item.id} value={item.id}>
                        {item.source === "background-ai" ? "AI" : "Tải lên"} · {item.name || item.id}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
