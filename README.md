# Mascot AI Studio

Ứng dụng local-first tạo video mascot bằng animation 2D xác định, preview/export dùng chung engine và FFmpeg chạy CPU.

**Đây là bản Lite đầu tiên đang phát triển, không phải toàn bộ sản phẩm 5 phase.** Luồng render offline hoạt động; nghiệm thu EAUT vẫn cần ảnh gốc đã duyệt, AI provider thật và audio tiếng Việt. Fixture được ghi nhãn, không được coi là đầu ra AI.

![Editor thực tế](docs/screenshots/editor.png)

## Có thể làm gì?

- Import PNG/JPG/WebP, giữ nguyên ảnh gốc; quản lý nhân vật.
- Chỉnh layer, pivot, parent, scale, rotation và face overlay thủ công; duyệt rig.
- Idle, wave/point với layer tay riêng, nod, blink và mouth animation theo audio.
- Tạo storyboard qua OpenAI / Gemini / Ollama đã cấu hình, hoặc fixture cố định được ghi nhãn.
- Nhập kịch bản thủ công, mỗi dòng một cảnh; dùng WAV để làm video thật hoàn toàn offline, không giả làm AI.
- Import WAV offline; tùy chọn OpenAI TTS hoặc Edge TTS online.
- Chỉnh từng cảnh, đổi nền/camera/tỷ lệ, nhân đôi/xóa/sắp xếp cảnh, hoàn tác lần lưu.
- Lưu SQLite, project revision, render queue, cancel/retry và cache từng cảnh.
- Xuất **MP4 H.264/AAC, WAV, SRT, VTT** thật.
- Electron development shell; chưa có installer production.

## Chạy nhanh trên máy này

Dependency và web build đã được cài trong workspace hiện tại:

```powershell
.\.venv\Scripts\python -m backend
```

Mở **http://127.0.0.1:8765**. Dừng bằng Ctrl+C.

Hoặc chạy desktop sau khi build:

```powershell
npm run desktop
```

## Cài mới

Yêu cầu: Python 3.11+ (máy kiểm thử: 3.14.5), Node.js 22.12+, FFmpeg + FFprobe trên PATH, khoảng 2 GB trống cho môi trường/browser và dung lượng render. Đã kiểm thử Windows 11, RAM 16 GB, Intel UHD770; không cần CUDA/Docker/model AI.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm ci
.\.venv\Scripts\python -m playwright install chromium
npm run build
.\.venv\Scripts\python -m backend
```

Hoặc `.\scripts\setup.ps1`. Chromium là dependency render, không phải model AI. Script không tải model.

Electron 45 tải binary desktop ở lần chạy đầu nếu chưa có cache; đây là dependency ứng dụng, không phải model AI.

SDK AI/TTS online **tùy chọn**:

```powershell
.\.venv\Scripts\python -m pip install -r requirements-providers.txt
```

Chi tiết: [INSTALLATION](docs/INSTALLATION.md).

## Tạo video đầu tiên

1. Chọn **Thử fixture offline** để kiểm tra toàn bộ pipeline không cần API. Audio fixture là âm tổng hợp, **không phải lời nói**.
2. Hoặc **Import mascot**, tạo storyboard, chọn **Chỉnh rig** để căn layer/face rồi xác nhận duyệt.
3. Cấu hình API key trong **Cấu hình** để viết kịch bản thật; ChatGPT Plus/Gemini Pro không thay thế API credit. Ollama cần được cài riêng.
   Không dùng AI? Chọn **Nhập kịch bản · không AI, offline**, mỗi dòng là một cảnh.
4. Chọn **Import WAV · local** cho từng cảnh; hoặc chọn provider TTS online, voice ID và bật quyền gửi lời thoại.
5. **Lưu → Xuất MP4**. Hàng đợi hiển thị tiến độ thật và các file tải xuống.
6. Sửa một cảnh → **Render lại cảnh này**. Render toàn project sau đó tái sử dụng cache cảnh không đổi.

Voice ID ví dụ: Edge `vi-VN-HoaiMyNeural`, `vi-VN-NamMinhNeural`, `en-US-AriaNeural`, `de-DE-KatjaNeural`; OpenAI `coral`. Khả dụng/quyền sử dụng tùy dịch vụ.

## Development & tests

```powershell
# Hai terminal cho hot reload UI
.\.venv\Scripts\python -m backend
npm run dev

.\.venv\Scripts\python -m pytest -q
npm test
npm run build
# Khi backend đang chạy:
.\.venv\Scripts\python -m scripts.e2e
# Smoke test cửa sổ Electron thật (Windows, backend đang chạy):
.\.venv\Scripts\python -m scripts.desktop_smoke
# Render fixture 30s, 9:16, 1080p không API:
.\.venv\Scripts\python -m scripts.render_fixture --full-hd --seconds 30
.\.venv\Scripts\python -m scripts.export_schema
.\.venv\Scripts\python -m scripts.verify_export workspace/renders/offline-fixture/video.mp4
```

Fixture MP4: `workspace/renders/offline-fixture/video.mp4`; thông số FFprobe nằm cạnh video. OpenAPI: `/docs`.

## Cấu hình & dữ liệu

- `MASCOT_WORKSPACE`: đường dẫn workspace; mặc định `workspace/`.
- `MASCOT_HOST`: chỉ loopback; mặc định `127.0.0.1`.
- `MASCOT_PORT`: mặc định `8765` (UI/Electron mặc định cũng dùng port này; đổi cần cập nhật origin/proxy).
- Key lưu OS keyring; có thể dùng `OPENAI_API_KEY`, `GEMINI_API_KEY` trong **process environment**. Không tự đọc `.env`; `.env.example` là tài liệu tham khảo.
- Không trả stored key về frontend, không tự tải model hoặc gọi provider nếu chưa bật quyền.
- Không có giới hạn chi tiêu theo tiền tệ trong app: thiết lập hạn mức tại tài khoản API.

## Giới hạn và troubleshooting

- Ảnh phẳng không tự biến thành rig toàn thân. Không có layer tay thì planner dùng nod/talk thay wave/point.
- Khẩu hình energy-based, không nhận dạng phoneme. Caption timing là ước lượng theo nhóm từ, không forced alignment.
- Chưa có multitrack editing đầy đủ, AI chat tool-calling, ComfyUI/video AI, Piper/Rhubarb, automatic segmentation hay generative pose sheets.
- API lỗi không bị thay bằng demo. Kiểm tra key/model, cài optional requirements, bật quyền gửi dữ liệu hoặc dùng WAV.
- `ffmpeg not found`: mở terminal mới sau khi cài FFmpeg, kiểm tra `ffmpeg -version`, `ffprobe -version`.
- Playwright báo thiếu browser: chạy `python -m playwright install chromium` bằng Python trong `.venv`.
- Port bận: dừng instance do bạn mở trước khi chạy instance khác.
- Keyring không khả dụng: dùng environment variable; không ghi key plaintext vào project.
- Nếu render bị ngắt: mở hàng đợi, chọn retry; cache cảnh đã hoàn thành được giữ.
- Phụ thuộc có cảnh báo deprecation được ghi trong [IMPLEMENTATION_STATUS](docs/IMPLEMENTATION_STATUS.md); không bị giấu.

## Tài liệu

[Repository research](docs/REPOSITORY_RESEARCH.md) · [Architecture](docs/ARCHITECTURE.md) · [User guide](docs/USER_GUIDE.md) · [Roadmap](docs/DEVELOPMENT_ROADMAP.md) · [Trạng thái và kiểm chứng](docs/IMPLEMENTATION_STATUS.md).

## License

License phát hành của source ứng dụng **chưa được chủ dự án lựa chọn** (`UNLICENSED`); không có tuyên bố toàn bộ stack là MIT. Không sao chép source/mascot từ các repo nghiên cứu. FFmpeg hiện cài trên máy là GPLv3+ và không được bundle. Quyền asset, giọng nói, model và dịch vụ độc lập với license code. Xem [THIRD_PARTY_LICENSES](docs/THIRD_PARTY_LICENSES.md) trước khi phân phối.
