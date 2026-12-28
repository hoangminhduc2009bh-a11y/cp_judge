# ⚡ CP Judge & Test Generator Studio

Công cụ giao diện đồ họa (GUI) hỗ trợ **sinh test**, **stress-test** và **chấm bài offline** cho lập trình thi đấu (Competitive Programming), tương thích cả **Windows** và **Linux**.

---

## ✨ Tính năng nổi bật

- **Hỗ trợ đa ngôn ngữ:** Chấm và sinh test bằng cả **C++ (`g++ -O2`)**, **Python**, hoặc file thực thi có sẵn (`.exe` / Linux binary).
- **2 cách nhập mã nguồn linh hoạt:** Duyệt file trực tiếp hoặc dán code ngay trong trình soạn thảo tích hợp (tự động nhận diện C++ / Python).
- **Chia Subtask kiểu Polygon Codeforces:**
  - Sửa trực tiếp số test (`Tests`) và điểm (`Points`) trên từng dòng.
  - Đổi nhanh chế độ tính điểm ngay trên dòng: **`EACH_TEST`** (chấm lẻ từng test) ⇄ **`COMPLETE_GROUP`** (AC toàn bộ test trong subtask mới có điểm).
  - Hỗ trợ **Checkbox** (có nút chọn tất cả) để xóa hoặc đổi `Points policy` hàng loạt.
- **3 chế độ hoạt động (tự ẩn/hiện tùy chọn liên quan):**
  - **Chấm toàn bộ & Tính điểm** (Stress-Test toàn bộ test, hỗ trợ Subtask).
  - **Dừng khi gặp lỗi** (Tìm test sai đầu tiên).
  - **Sinh bộ test Themis** (Xuất tự động cấu trúc thư mục `<TASK>/Test01/<TASK>.INP` và `<TASK>.OUT`).
- **Tiện ích kiểm lỗi nhanh:**
  - **Side-by-side Diff:** Nhấp đúp vào dòng lỗi (`WA`/`TLE`/`RTE`) để so sánh `OUTPUT` và `ANSWER` cạnh nhau, tự tô màu dòng lệch.
  - **Chạy lại riêng test lỗi (`↻ CHẠY LẠI LỖI`):** Sửa code xong chấm lại đúng các test vừa fail mà không cần sinh lại từ đầu.
  - **Thống kê thời gian thực:** Hiển thị `Max Time`, `Avg Time` và tự xuất log gọn vào `wrong_tests_log.txt`.
- **Nút Hướng dẫn (`?`) tích hợp:** Có sẵn hướng dẫn dùng, code mẫu (`gen.cpp`, `gen_subtask.cpp`, `gen.py`), và **mẫu Prompt AI** copy nhanh.

---

## 📦 Yêu cầu môi trường

- **Python 3** kèm thư viện giao diện **`tkinter`**
- Trình biên dịch **`g++`** (nếu chấm hoặc sinh test bằng C++)

---

## 🚀 Cách cài đặt & chạy

### Trên Windows
```powershell
python CP_Judge_Studio.py
```

### Trên Linux (Ubuntu / Debian)
```bash
sudo apt update && sudo apt install -y python3 python3-tk g++
python3 CP_Judge_Studio.py
```

*(Từ lần sau chỉ cần chạy `python3 CP_Judge_Studio.py`)*

---

## 🛠 Đóng gói thành file chạy độc lập (PyInstaller)

### Windows (xuất `.exe`)
```powershell
pip install pyinstaller
pyinstaller --onefile --windowed --name "CP_Judge_Studio" CP_Judge_Studio.py
```
File thành phẩm nằm tại: `dist\CP_Judge_Studio.exe`

### Linux (xuất binary)
```bash
pip3 install pyinstaller --break-system-packages
pyinstaller --onefile --windowed --name "CP_Judge_Studio" CP_Judge_Studio.py
chmod +x dist/CP_Judge_Studio
```
File thành phẩm nằm tại: `dist/CP_Judge_Studio`

---

## 🧩 Định dạng file sinh test (`gen`)

Tool tự động gọi file `gen` kèm **3 tham số dòng lệnh**:
```text
gen <test_idx> <total_tests> <subtask_id>
```
- `argv[1]` / `sys.argv[1]`: chỉ số test hiện tại (`1..N`).
- `argv[2]` / `sys.argv[2]`: tổng số test (`N`).
- `argv[3]` / `sys.argv[3]`: chỉ số subtask (`1, 2, 3...`).

> **Lưu ý:** Code `code`, `solve`, `gen` đọc từ `stdin` và in ra `stdout` (không dùng `freopen` khi chạy stress-test).

---

## 📄 Giấy phép

Phát hành cho mục đích học tập và luyện tập lập trình thi đấu.