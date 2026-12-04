# Hướng dẫn sử dụng

## Kiểm tra offline
Mở app, chọn fixture offline. Nhân vật Orbit là ảnh test tự tạo, **không phải EAUT**. Các âm kiểm thử chỉ dùng để kiểm tra khẩu hình/audio; không giả làm giọng nói. Mở editor, chọn cảnh, phát preview hoặc kéo frame slider. Chọn Xuất MP4 và xem trạng thái trong Render.

## Dùng mascot thật
1. Import PNG/JPG/WebP. Ảnh gốc được giữ nguyên, app render bản PNG đã chuẩn hóa.
2. Chọn nhân vật trong thư viện, tạo storyboard qua provider đã cấu hình hoặc fixture cố định để thử.
3. Mở Chỉnh rig. Một ảnh phẳng là một pose; import thêm ảnh layer và chọn từ danh sách asset nếu đã có các phần tách.
4. Chỉnh X/Y, pivot, parent, rotation, scale, z, opacity. Role `arm` cho phép wave/point.
5. Face overlay chỉ phù hợp sau khi căn mắt/miệng và kiểm tra che phủ; mặc định tắt cho ảnh import.
6. Xác nhận duyệt rồi Lưu rig. App không tự suy đoán rằng ảnh bất kỳ có thể tách tay/chân chính xác.

## Kịch bản và thoại
Settings nhận API key qua ô password, lưu OS keyring; không hiển thị lại giá trị. Chọn provider trong Tạo video. OpenAI/Gemini cần quyền gửi prompt; Ollama phải chạy ở loopback. Lỗi provider không tạo nội dung giả.

Không có API/LLM: chọn **Nhập kịch bản · không AI, offline**. Mỗi dòng không rỗng là một cảnh, lời thoại giữ nguyên văn bản bạn nhập. Dùng ảnh của bạn và WAV của từng cảnh sẽ tạo video offline không mang watermark fixture; đây là kịch bản thủ công, không phải AI viết.

TTS ở panel Voice: `import` để dùng PCM WAV từng cảnh; `edge` online với voice ID ngôn ngữ; `openai` với voice ID hỗ trợ như `coral`. TTS online cần quyền gửi lời thoại riêng trong project. Chọn fixture chỉ cho project demo.

### Giọng đọc trong Xưởng EUNO

- Theo cách đọc đã được người dùng xác nhận, tên **EUNO** được đưa vào TTS thành **“Oi Nô”** trong thoại Việt (`Oino` trong thoại Đức). Nội dung trên hình, tên nhân vật và phụ đề vẫn viết **EUNO**. Sau khi đổi cách đọc, cần tạo bản xem trước/xuất MP4 mới; file cũ không tự thay đổi.

- Tiếng Đức mặc định đọc **0,75×**, nghỉ **0,55 giây** sau mỗi câu. Có thể kéo **Tốc độ đọc** và chỉnh **Nghỉ sau câu** ở từng lượt thoại tiếng Đức; nút **Đọc chậm tất cả câu Đức** áp dụng lại mức này cho cả kịch bản, không đổi thoại Việt.
- Mỗi vai có giọng Việt riêng: nữ **Trúc Ly**, nam **Hải Đăng**, EUNO **Adam bựa**. Có thể đổi trong thẻ nhân vật; đổi loại nhân vật sẽ gán lại giọng mặc định theo vai.
- **Mẫu giọng Đức riêng** chọn một model Piper đã cài cho từng nhân vật. Chọn model riêng mặc định dùng **Giọng gốc · Không biến âm**; **Sắc giọng Đức** cho phép đổi cao độ nếu muốn.
- Máy hiện chỉ có model Đức `de_DE-thorsten-medium`. Khi cùng dùng model này, nữ/EUNO là các bản biến âm, **không phải ba model giọng độc lập**. Không tự tải thêm model hoặc chuyển sang dịch vụ online.
- Sau khi cài thêm, Xưởng tự gán mẫu đã có theo vai: nữ **Kerstin medium**, nam **Thorsten medium**, EUNO **Eva x-low**; cả ba dùng cao độ gốc. Người dùng vẫn có thể đổi mẫu/sắc giọng riêng.
- Đổi giọng/tốc độ làm bản xem trước cũ hết hiệu lực. Bấm **Xem Trước Video Ngay** để nghe lại rồi xuất MP4 mới; các video đã xuất không tự thay đổi.
- Thiếu VieNeu/Piper cần cấu hình trước khi dựng; Xưởng không tự thay phần đọc bằng im lặng.

Người dùng đã cho phép cài thêm hai mẫu Đức offline, nhưng lần tải ngày 04/12/2026 bị chặn bởi lỗi kết nối CDN Hugging Face; **hai mẫu bổ sung chưa được cài**. Khi máy truy cập được kho model, chạy từ thư mục dự án:

```powershell
.\.venv\Scripts\python -m scripts.install_german_voices --allow-download
```

Lệnh chỉ tải Kerstin medium và Eva x-low (tổng khoảng 84 MB), kiểm tra kích thước/checksum theo revision cố định và lưu model card/nguồn. Không ghi đè model có nội dung khác, không tự thay bằng giọng online. Kerstin medium cần Piper ≥1.5 (máy hiện có 1.9.0). Chất lượng Eva được upstream xếp `x_low`; cần nghe duyệt trước khi dùng chính thức. Quyền phát hành/thương mại vẫn cần rà soát riêng theo model card/dataset.

## Chỉnh cảnh
Chọn trong storyboard/timeline. Sửa lời thoại, action, nền, camera, vị trí, scale và fade. Dùng nút lên/xuống, nhân đôi, xóa. Đây là scene editor, **chưa phải timeline đa track chuyên sâu**. Lưu trước khi rời editor; Undo chỉ hoàn tác lần lưu project, chưa có undo từng thao tác rig.

## Render và sửa lại
Xuất MP4 tạo job có snapshot độc lập. Thay đổi đang chỉnh không ảnh hưởng job đang chạy. Job hiển thị speech, frames, composition và tiến độ; hủy sẽ được quan sát giữa các stage/frame, không thể hủy tức thì một request TTS đang chờ.

Render lại cảnh tạo file riêng cho cảnh được chọn. Render toàn project sau đó dùng cache cho cảnh không thay đổi. Voice/settings/audio/rig thay đổi sẽ làm cache phù hợp mất hiệu lực.

Job hoàn tất có MP4, WAV, SRT, VTT và player. Thời lượng thật có thể dài hơn mục tiêu nếu thoại dài; app không cắt cụt lời nói. Preview sau render lấy audio/cues thực tế của đúng revision đã render. Việc đổi voice/scene trước lần lưu tiếp theo cần render mới để cập nhật audio.

## EAUT
`assets/characters/eaut/profile.json` là hồ sơ đặc tả chờ ảnh gốc. Không có ảnh EAUT được bịa ra hoặc logo EAUT sinh lại trong fixture. Import ảnh/logo gốc đã được chủ sở hữu duyệt trước khi tạo video mang thương hiệu.
