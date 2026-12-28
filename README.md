# SmartNest | Phòng khách

**Lê Văn Khải · Ứng dụng IoT · PyQt5**

Ba công tắc điều khiển đèn trần, quạt và máy lạnh mô phỏng. Biểu đồ ngoài trời dùng số đo tại trạm Tân Sơn Nhất (VVTS), TP.HCM. Đường trắng biểu diễn 12 giờ vừa qua, đường vàng đứt nét dự báo từng giờ cho 6 giờ tiếp theo.

Logo ở góc trái phía trên và biểu tượng cửa sổ dùng chung ảnh nền trong suốt `assets/smartnest.png`. Tên Lê Văn Khải nằm dưới tên ứng dụng.

![Cửa sổ SmartNest khi nhận được thời tiết](preview.png)

## 1. Chạy trong VS Code trên Windows 11

Dùng **Python 3.12 x64** và chọn cài Python Launcher. Nếu dùng F5, cài thêm hai extension **Python** và **Python Debugger** của Microsoft trong VS Code.

1. Giải nén toàn bộ ZIP vào thư mục có quyền ghi, ví dụ `D:\IoT`.
2. Chọn **File → Open Folder** và mở **SmartNest**, thư mục chứa trực tiếp `main.py` và `run.cmd`.
3. Mở **Terminal → New Terminal**. Chạy lệnh sau trong PowerShell hoặc Command Prompt.

```powershell
.\run.cmd
```

Lần đầu cần Internet để tải thư viện. Chương trình tạo `.venv`, cài các gói còn thiếu và chạy ứng dụng. Mỗi lần khởi động, PyQt5 đọc `dashboard.ui` rồi tự tạo hoặc cập nhật `ui_dashboard.py` nếu cần. Bạn không cần mở Qt Designer, cài Qt Creator hay sửa file giao diện.

Sau lần cài đầu, có thể chạy lại lệnh trên hoặc nhấn **F5** và chọn cấu hình **SmartNest**. Nếu dùng nút chạy Python của VS Code, nhấn **Ctrl + Shift + P → Python: Select Interpreter** rồi chọn `.venv\Scripts\python.exe`, mở `main.py` và bấm **Run Python File**.

**Khi lên lớp**, để dùng bản lưu quan trắc khi Wi-Fi yếu, chạy lệnh sau. Nút làm mới thời tiết vẫn cho phép thử tải dữ liệu thật nếu bạn chủ động bấm.

```powershell
.\run.cmd --offline
```

## 2. Tự tạo venv để giải thích cho thầy

Bạn có thể bỏ qua phần này nếu đã chạy thành công bằng `run.cmd`. Các lệnh dưới đây gọi trực tiếp Python của môi trường ảo, dùng được cả khi PowerShell chặn Activate.ps1.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

- `venv` tách các gói của đồ án khỏi Python hệ thống.
- `PyQt5` tạo giao diện, xử lý nút nhấn và vẽ đồ thị bằng QPainter.
- `requests` tải thời tiết mà không cần API key.
- `numpy` chạy mô hình đã huấn luyện. Không cần GPU hay PyTorch để demo.

## 3. Demo khoảng một phút

1. **Bật/tắt thiết bị.** Lúc mở, đèn và quạt bật nên tổng công suất minh họa là 67 W. Bấm quạt để dừng cánh quay, tổng giảm còn 12 W. Bật lại quạt và bật máy lạnh, tổng tăng lên 967 W. Bấm **Tắt tất cả** để đưa tổng về 0 W.
2. **Cập nhật thời tiết.** Bấm mũi tên tròn cạnh TP. Hồ Chí Minh. Khi có kết nối, ứng dụng tự kiểm tra mỗi 15 phút. Số liệu thay đổi khi trạm công bố bản tin tròn giờ tiếp theo. Dòng dưới cùng ghi ngày và giờ của số đo. Đồng hồ góc trên bên phải là giờ Việt Nam hiện tại.
3. **Đọc dự báo.** Rê chuột qua từng chấm vàng để đọc ngày, giờ và nhiệt độ dự báo. Số vàng lớn là dự báo ở giờ thứ sáu tính từ lần đo cuối. Ví dụ, với số đo lúc 19 giờ, điểm cuối là 1 giờ sáng ngày hôm sau.
4. **Giải thích với thầy.** “Em lấy nhiệt độ và độ ẩm 24 giờ gần nhất tại trạm Tân Sơn Nhất, kết hợp thông tin về giờ trong ngày và mùa trong năm. Mô hình dự báo nhiệt độ từng giờ trong sáu giờ tới. Ba công tắc chỉ điều khiển thiết bị mô phỏng trong phòng.”

**Khi mất mạng** — Ứng dụng hiển thị “Bản lưu” kèm mốc đo. Nếu máy chưa lưu bản tin nào, chương trình dùng 24 quan trắc thật kèm trong ZIP, kết thúc lúc 19 giờ ngày 28/12/2026. Dự báo lúc này được tính tại thời điểm đã lưu, có thể đã qua so với thời gian hiện tại. Nếu API trả về dữ liệu trễ hơn 90 phút, ứng dụng ghi “Dữ liệu cũ”. Bản lưu của máy nằm trong `%LOCALAPPDATA%\SmartNest\vvts.json`.

## 4. Dữ liệu, mô hình và kết quả

- **Huấn luyện.** `download_history.py` tải dữ liệu trạm VVTS từ [Iowa Environmental Mesonet](https://mesonet.agron.iastate.edu/request/download.phtml). File `data/vvts_hourly.csv` có 42.856 mốc giờ sau khi lọc. Thời gian đã đổi sang UTC+7, nhiệt độ từ °F sang °C. Loại bản ghi thiếu nhiệt độ hoặc độ ẩm, bỏ các cửa sổ bị khuyết giờ. Không tự sinh số đo để lấp chỗ trống.
- **Chạy ứng dụng.** `weather.py` đọc [bản tin METAR từ NOAA Aviation Weather Center](https://aviationweather.gov/data/api/) cho cùng [trạm VVTS](https://mesonet.agron.iastate.edu/sites/site.php?network=VN__ASOS&station=VVTS). Chọn 24 mốc tròn giờ liên tục mới nhất trong 72 giờ. Độ ẩm trực tuyến được tính gần đúng từ nhiệt độ và điểm sương. Một trạm chỉ đại diện cho khu vực trạm. Các quận khác có thể có nhiệt độ khác.
- **Mô hình.** LSTM một tầng với 32 phần tử trạng thái ẩn. Mỗi giờ gồm nhiệt độ, độ ẩm và 4 giá trị sin/cos biểu diễn chu kỳ ngày và năm. Lớp tuyến tính trả về 6 mức thay đổi so với nhiệt độ cuối cùng. Cộng lại số đo cuối để có 6 nhiệt độ dự báo. File `assets/vvts.npz` đã chứa trọng số. Ứng dụng chỉ suy luận qua NumPy.
- **Biểu đồ.** `widgets.py` dùng QPainter vẽ 13 điểm quan trắc cách nhau một giờ, bao phủ 12 giờ, và 6 điểm dự báo. `main.py` tách luồng cập nhật thời tiết khỏi các nút trong `room.py`. Bấm công tắc không gọi API hay làm thay đổi nhiệt độ.

### Kiểm tra theo thời gian

Chia dữ liệu theo năm trước khi tạo chuỗi, mỗi chuỗi gồm 24 mốc đầu vào và 6 mốc cần dự báo. Các chuỗi trong cùng tập trượt mỗi lần một giờ nên có thể chồng lấp.

| Tập | Thời gian | Số chuỗi |
|---|---|---:|
| Huấn luyện | 2022–2024 | 24.365 |
| Chọn mô hình | 2025 | 7.655 |
| Kiểm tra | 01/01–30/11/2026 | 7.612 |

Sai số tuyệt đối trung bình (MAE) càng thấp càng tốt. Cột cuối dùng chính nhiệt độ gần nhất để dự báo cho tất cả các giờ tới.

| Mốc dự báo | LSTM | Giữ nguyên nhiệt độ |
|---|---:|---:|
| +1 giờ | 0,57 °C | 0,74 °C |
| +2 giờ | 0,71 °C | 1,30 °C |
| +3 giờ | 0,79 °C | 1,81 °C |
| +4 giờ | 0,85 °C | 2,28 °C |
| +5 giờ | 0,89 °C | 2,70 °C |
| +6 giờ | 0,93 °C | 3,06 °C |
| **Trung bình** | **0,79 °C** | **1,98 °C** |

Đây là kết quả trên dữ liệu lịch sử của một trạm. Sai số từng lần dự báo có thể lớn hơn. Để kiểm chứng các số trên bằng chính mô hình NumPy, chạy lệnh sau trong môi trường demo.

```powershell
.\.venv\Scripts\python.exe evaluate.py
```

## 5. Kiểm tra và gỡ lỗi

- Nếu báo không tìm thấy Python, kiểm tra `py -3.12 --version` hoặc `python --version`. Cài Python 3.12 x64 và mở lại VS Code nếu thiếu.
- Nếu báo thiếu thư viện, kiểm tra thư mục hiện tại chứa `requirements.txt` rồi chạy lại các lệnh ở mục 2.
- Nếu không thấy giao diện sau khi bấm F5, kiểm tra đã mở đúng thư mục **SmartNest** và đã chạy `run.cmd` ít nhất một lần.
- Nếu gặp lỗi DLL của Qt, dùng đúng Python x64 trong `.venv`. Tránh chạy từ môi trường Anaconda có bản Qt khác.
- Lệnh dưới đây chạy tám kiểm tra cục bộ, bao gồm tám tổ hợp bật/tắt và lỗi mạng giả lập.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 6. Huấn luyện lại nếu muốn tìm hiểu sâu

Bỏ qua khi demo. Trọng số đã có ở `assets/vvts.npz`. Nếu muốn tái tạo, dùng môi trường riêng sau. Script sẽ ghi lại file trọng số trong dự án, nên hãy sao chép dự án trước nếu muốn giữ cả hai bản.

```powershell
py -3.12 -m venv .venv-train
.\.venv-train\Scripts\python.exe -m pip install numpy==2.3.5
.\.venv-train\Scripts\python.exe -m pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cpu
.\.venv-train\Scripts\python.exe train_lstm.py
```

`train_lstm.py` đọc CSV có sẵn, chọn epoch theo MAE trên năm 2025 và kiểm tra bộ trọng số NumPy với PyTorch. Kết quả ghi vào `data/metrics.json`. Bản bàn giao chọn epoch 19. Có thể có sai khác nhỏ khi huấn luyện lại trên phần cứng khác.

Nếu cần tự tải lại dữ liệu từ IEM, chạy lệnh dưới đây trước khi huấn luyện. Script giữ cố định khoảng thời gian để có thể đối chiếu, ghi lại file CSV và đợi 10 giây giữa các lần tải theo năm. Nguồn API có thể điều chỉnh bản tin lưu trữ.

```powershell
.\.venv\Scripts\python.exe download_history.py
```

## Ghi nhận nguồn

Bản demo dựa trên [SmartNest-HCMUTE của tienthinh2006](https://github.com/tienthinh2006/SmartNest-HCMUTE). Ba công tắc, chức năng tắt tất cả, bố cục Qt và hình nền phòng khách từ bản SmartNest PyQt5 được giữ lại. Mô hình nhiệt độ phòng cũ đã được thay bằng mô hình nhiệt độ ngoài trời. Giao diện lấy cảm hứng từ Apple Home. Hình nền được tạo riêng cho bản demo.
