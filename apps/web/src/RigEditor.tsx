import { useState } from "react";
import type { Asset, Character, Layer } from "./types";

interface Props { character: Character; assets: Asset[]; onChange: (value: Character) => void; onSave: () => void }

export default function RigEditor({ character, assets, onChange, onSave }: Props) {
  const [selected, setSelected] = useState(character.layers[0]?.id ?? "");
  const layer = character.layers.find(item => item.id === selected) ?? character.layers[0];
  const patchLayer = (patch: Partial<Layer>) => onChange({
    ...character, approved: false,
    layers: character.layers.map(item => item.id === layer.id ? { ...item, ...patch } : item),
  });
  const numberField = (label: string, field: keyof Layer, step = 1) => <label key={field}>{label}
    <input type="number" step={step} value={Number(layer[field])}
      onChange={e => { if (e.target.value) patchLayer({ [field]: Number(e.target.value) }); }} />
  </label>;
  return <div className="rig-form">
    <p className="notice">Layer cần được tách và duyệt thủ công. Một ảnh phẳng chỉ có thể bob/nod; vẫy tay cần layer tay riêng. Face overlay có thể che ảnh gốc: luôn kiểm tra preview.</p>
    <label>Nhân vật<input value={character.name} onChange={e => onChange({ ...character, name: e.target.value })} /></label>
    <label>Layer<select value={layer.id} onChange={e => setSelected(e.target.value)}>
      {character.layers.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
    </select></label>
    <div className="form-grid">
      {numberField("X", "x")}{numberField("Y", "y")}
      {numberField("Pivot X (0–1)", "pivotX", 0.01)}{numberField("Pivot Y (0–1)", "pivotY", 0.01)}
      {numberField("Rotation °", "rotation")}{numberField("Scale", "scale", 0.05)}
      {numberField("Z-index", "z")}{numberField("Opacity (0–1)", "opacity", 0.05)}
    </div>
    <label>Vai trò<select value={layer.role} onChange={e => patchLayer({ role: e.target.value })}>
      {["body", "head", "arm", "logo", "accessory"].map(role => <option key={role}>{role}</option>)}
    </select></label>
    <label>Parent<select value={layer.parent ?? ""} onChange={e => patchLayer({ parent: e.target.value || null })}>
      <option value="">Root</option>
      {character.layers.filter(item => item.id !== layer.id).map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
    </select></label>
    <label className="check"><input type="checkbox" checked={layer.visible}
      onChange={e => patchLayer({ visible: e.target.checked })} /> Hiển thị layer</label>
    <label>Thêm layer từ ảnh đã import<select value="" onChange={e => {
      if (!e.target.value) return;
      const id = crypto.randomUUID().replaceAll("-", "");
      onChange({ ...character, approved: false, layers: [...character.layers, {
        id, name: "New layer", assetId: e.target.value, parent: null, role: "accessory",
        x: 200, y: 250, pivotX: 0.5, pivotY: 0.5, rotation: 0, scale: 1,
        opacity: 1, z: character.layers.length, visible: true,
      }] });
      setSelected(id);
    }}>
      <option value="">Chọn asset…</option>
      {assets.filter(item => item.mime === "image/png").map(item => <option key={item.id} value={item.id}>{item.id.slice(0, 12)}</option>)}
    </select></label>
    <button className="danger" disabled={character.layers.length < 2} onClick={() => onChange({
      ...character, approved: false, layers: character.layers.filter(item => item.id !== layer.id)
        .map(item => item.parent === layer.id ? { ...item, parent: null } : item),
    })}>Xóa layer</button>
    <hr />
    <label className="check"><input type="checkbox" checked={character.face.enabled}
      onChange={e => onChange({ ...character, approved: false, face: { ...character.face, enabled: e.target.checked } })} />
      Bật mắt / miệng overlay
    </label>
    {character.face.enabled ? <div className="form-grid">
      {(["x", "y", "eyeGap", "eyeY", "eyeRadius", "mouthY", "mouthWidth"] as const).map(field =>
        <label key={field}>{field}<input type="number" value={character.face[field]} onChange={e => {
          if (e.target.value) onChange({ ...character, approved: false,
            face: { ...character.face, [field]: Number(e.target.value) } });
        }} /></label>)}
    </div> : null}
    <label>Quy tắc nhận diện<textarea value={character.identityRules.join("\n")} onChange={e => onChange({
      ...character, identityRules: e.target.value.split("\n"),
    })} /></label>
    <label className="check"><input type="checkbox" checked={character.approved}
      onChange={e => onChange({ ...character, approved: e.target.checked })} />
      Tôi đã duyệt rig và quyền sử dụng ảnh
    </label>
    <button className="primary" onClick={onSave}>Lưu rig</button>
  </div>;
}
