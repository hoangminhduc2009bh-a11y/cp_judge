import os
import sys
import json
import time
import shutil
import signal
import threading
import subprocess
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

IS_WIN = sys.platform == "win32"
CREATE_NO_WINDOW = 0x08000000 if IS_WIN else 0
PYTHON_CMD = "python" if IS_WIN else (shutil.which("python3") and "python3" or "python")
CONFIG_FILE = "cp_judge_config.json"

# ================= BẢNG MÀU CYBER NEON =================
BG_MAIN = "#0f172a"
BG_CARD = "#1e293b"
BG_INPUT = "#0b1120"
FG_TEXT = "#f8fafc"
FG_MUTED = "#94a3b8"
ACCENT_CYAN = "#38bdf8"
ACCENT_PURPLE = "#c084fc"
ACCENT_GREEN = "#10b981"
ACCENT_RED = "#ef4444"
ACCENT_AMBER = "#f59e0b"
ACCENT_BLUE = "#3b82f6"
# =======================================================

SAMPLE_GEN_CPP = """// gen.cpp - Mau sinh test co ban (nhan chi so test & tong so test)
#include <iostream>
#include <random>
#include <chrono>

int main(int argc, char* argv[]) {
    int test_idx = (argc > 1) ? std::stoi(argv[1]) : 1;
    int total_tests = (argc > 2) ? std::stoi(argv[2]) : 20;

    uint64_t seed = std::chrono::high_resolution_clock::now().time_since_epoch().count()
                    ^ (static_cast<uint64_t>(test_idx) * 1000003ULL);
    std::mt19937_64 rng(seed);

    std::uniform_int_distribution<int> dist_n(1, 20);
    std::uniform_int_distribution<int> dist_a(-100, 100);

    int n = dist_n(rng);
    std::cout << n << "\\n";
    for (int i = 0; i < n; ++i) {
        if (i > 0) std::cout << " ";
        std::cout << dist_a(rng);
    }
    std::cout << "\\n";
    return 0;
}
"""

SAMPLE_GEN_SUBTASK_CPP = """// gen_subtask.cpp - Mau sinh test CO CHIA SUBTASK
// Tool tu dong truyen 3 tham so:
//   argv[1] = chi so test (1..N)
//   argv[2] = tong so test (N)
//   argv[3] = chi so subtask (1, 2, 3...)
#include <iostream>
#include <random>
#include <chrono>

int main(int argc, char* argv[]) {
    int test_idx = (argc > 1) ? std::stoi(argv[1]) : 1;
    int total_tests = (argc > 2) ? std::stoi(argv[2]) : 20;
    int subtask = (argc > 3) ? std::stoi(argv[3]) : 1;

    uint64_t seed = std::chrono::high_resolution_clock::now().time_since_epoch().count()
                    ^ (static_cast<uint64_t>(test_idx) * 1000003ULL)
                    ^ (static_cast<uint64_t>(subtask) * 9176ULL);
    std::mt19937_64 rng(seed);

    int max_n = 100000;
    if (subtask == 1) {
        max_n = 100;
    } else if (subtask == 2) {
        max_n = 5000;
    } else {
        max_n = 100000;
    }

    std::uniform_int_distribution<int> dist_n(1, max_n);
    std::uniform_int_distribution<long long> dist_a(-1000000, 1000000);

    int n = dist_n(rng);
    std::cout << n << "\\n";
    for (int i = 0; i < n; ++i) {
        if (i > 0) std::cout << " ";
        std::cout << dist_a(rng);
    }
    std::cout << "\\n";
    return 0;
}
"""

SAMPLE_GEN_PY = """# gen.py - Mau sinh test Python (ho tro ca subtask qua sys.argv)
import sys
import random

test_idx = int(sys.argv[1]) if len(sys.argv) > 1 else 1
total_tests = int(sys.argv[2]) if len(sys.argv) > 2 else 20
subtask = int(sys.argv[3]) if len(sys.argv) > 3 else 1

max_n = 100 if subtask == 1 else 5000
n = random.randint(1, max_n)
print(n)
print(" ".join(str(random.randint(-100, 100)) for _ in range(n)))
"""

AI_PROMPT_FULL = """Hãy viết file `gen.cpp` (C++17) để sinh bộ test cho bài toán sau:
[DÁN ĐỀ BÀI VÀ GIỚI HẠN VÀO ĐÂY]

Yêu cầu kỹ thuật BẮT BUỘC:
1. Đọc tham số dòng lệnh:
   - `int test_idx = (argc > 1) ? std::stoi(argv[1]) : 1;`
   - `int total_tests = (argc > 2) ? std::stoi(argv[2]) : 100;`
2. Khởi tạo seed ngẫu nhiên bằng `std::mt19937_64` kết hợp `steady_clock`/`high_resolution_clock` và `test_idx` để mỗi test khác nhau.
3. In dữ liệu ra `std::cout` (không dùng `freopen`, không dùng `testlib.h`).
4. Bao gồm cả test biên nhỏ (những `test_idx` đầu) và test max giới hạn (những `test_idx` sau).
5. Chỉ xuất ra mã nguồn C++ sạch, không cảnh báo biên dịch."""

AI_PROMPT_SUBTASK = """Hãy viết file `gen.cpp` (C++17) để sinh bộ test CÓ CHIA SUBTASK cho bài toán sau:
[DÁN ĐỀ BÀI, GIỚI HẠN TỪNG SUBTASK VÀO ĐÂY]

Yêu cầu kỹ thuật BẮT BUỘC:
1. Đọc đúng 3 tham số dòng lệnh:
   - `int test_idx = (argc > 1) ? std::stoi(argv[1]) : 1;`
   - `int total_tests = (argc > 2) ? std::stoi(argv[2]) : 20;`
   - `int subtask = (argc > 3) ? std::stoi(argv[3]) : 1;`
2. Phân nhánh rõ ràng theo `if (subtask == 1) ... else if (subtask == 2) ...` đúng giới hạn đề bài.
3. Dùng `std::mt19937_64` trộn `test_idx` và `subtask` làm seed.
4. In dữ liệu ra `std::cout` (KHÔNG dùng `freopen`, KHÔNG dùng `testlib.h`).
5. Đảm bảo test cuối mỗi subtask sinh sát giới hạn tối đa của subtask đó."""


def detect_language_from_code(code: str):
    c_lower = code.lower()
    cpp_signals = ["#include", "int main(", "using namespace", "std::", "cin >>", "cout <<", "scanf(", "printf("]
    py_signals = ["def ", "import ", "from ", "print(", "elif ", "if __name__", "sys.stdin"]
    cpp_score = sum(1 for sig in cpp_signals if sig in c_lower)
    py_score = sum(1 for sig in py_signals if sig in c_lower)
    if cpp_score > py_score and cpp_score >= 1:
        return "cpp"
    if py_score > cpp_score and py_score >= 1:
        return "py"
    return None


class SourceInputWidget(ttk.Frame):
    def __init__(self, parent, title: str, default_file: str, log_callback=None):
        super().__init__(parent, style="Card.TFrame")
        self.title = title
        self.log_callback = log_callback

        self.var_source_type = tk.StringVar(value="file")
        self.var_filepath = tk.StringVar(value=default_file)
        self.var_lang = tk.StringVar(value="cpp")

        top_bar = ttk.Frame(self, style="Card.TFrame")
        top_bar.pack(fill=tk.X, pady=(6, 6), padx=8)

        ttk.Label(top_bar, text="Nguồn:", style="CardBold.TLabel").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(
            top_bar, text="Từ đường dẫn file", variable=self.var_source_type, value="file",
            style="Card.TRadiobutton", command=self._toggle_mode
        ).pack(side=tk.LEFT, padx=(0, 12))
        ttk.Radiobutton(
            top_bar, text="Dán / Nhập code trực tiếp", variable=self.var_source_type, value="paste",
            style="Card.TRadiobutton", command=self._toggle_mode
        ).pack(side=tk.LEFT)

        # Panel 1: File
        self.file_panel = ttk.Frame(self, style="Card.TFrame")
        ttk.Label(self.file_panel, text="Đường dẫn tệp (.cpp / .py / binary):", style="Card.TLabel").pack(anchor=tk.W, padx=8, pady=(4, 4))

        path_row = ttk.Frame(self.file_panel, style="Card.TFrame")
        path_row.pack(fill=tk.X, padx=8, pady=(0, 8))
        self.entry_path = ttk.Entry(path_row, textvariable=self.var_filepath, style="Dark.TEntry")
        self.entry_path.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        ttk.Button(path_row, text="📂 Duyệt...", style="Blue.TButton", command=self._browse_file).pack(side=tk.LEFT)

        btn_row = ttk.Frame(self.file_panel, style="Card.TFrame")
        btn_row.pack(fill=tk.X, padx=8)
        ttk.Button(btn_row, text="📝 Đọc nội dung tệp vào khung dán", style="Purple.TButton", command=self._load_file_to_editor).pack(side=tk.LEFT)

        # Panel 2: Paste
        self.paste_panel = ttk.Frame(self, style="Card.TFrame")
        paste_toolbar = ttk.Frame(self.paste_panel, style="Card.TFrame")
        paste_toolbar.pack(fill=tk.X, pady=(0, 6), padx=8)

        ttk.Label(paste_toolbar, text="Ngôn ngữ:", style="CardBold.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        ttk.Radiobutton(paste_toolbar, text="C++", variable=self.var_lang, value="cpp", style="Card.TRadiobutton").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(paste_toolbar, text="Python", variable=self.var_lang, value="py", style="Card.TRadiobutton").pack(side=tk.LEFT, padx=(0, 12))

        ttk.Button(paste_toolbar, text="📋 Dán", style="Blue.TButton", command=self._paste_clipboard).pack(side=tk.LEFT, padx=(0, 4))
        ttk.Button(paste_toolbar, text="🗑 Xóa", style="RedSmall.TButton", command=self._clear_editor).pack(side=tk.LEFT)

        editor_wrap = ttk.Frame(self.paste_panel, style="Card.TFrame")
        editor_wrap.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        self.txt_code = tk.Text(
            editor_wrap,
            font=("Consolas" if IS_WIN else "Monospace", 10),
            wrap=tk.NONE,
            undo=True,
            bg=BG_INPUT,
            fg="#38bdf8",
            insertbackground="#f43f5e",
            selectbackground="#334155",
            selectforeground="#ffffff",
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground="#334155",
            highlightcolor=ACCENT_CYAN,
            padx=8,
            pady=6,
        )
        y_scroll = ttk.Scrollbar(editor_wrap, orient=tk.VERTICAL, command=self.txt_code.yview)
        x_scroll = ttk.Scrollbar(editor_wrap, orient=tk.HORIZONTAL, command=self.txt_code.xview)
        self.txt_code.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        self.txt_code.grid(row=0, column=0, sticky="nsew")
        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")
        editor_wrap.rowconfigure(0, weight=1)
        editor_wrap.columnconfigure(0, weight=1)

        self._toggle_mode()

    def set_code_content(self, code: str, lang: str = "cpp"):
        self.var_lang.set(lang)
        self.var_source_type.set("paste")
        self.txt_code.delete("1.0", tk.END)
        self.txt_code.insert("1.0", code)
        self._toggle_mode()

    def _log(self, msg: str, level: str = "INFO"):
        if self.log_callback:
            self.log_callback(msg, level)

    def _auto_switch_lang(self, code: str):
        detected = detect_language_from_code(code)
        if detected and detected != self.var_lang.get():
            old_name = "C++" if self.var_lang.get() == "cpp" else "Python"
            new_name = "C++" if detected == "cpp" else "Python"
            self.var_lang.set(detected)
            self._log(f"[{self.title}] Tự động chuyển ngôn ngữ từ {old_name} → {new_name}.", "WARN")

    def _toggle_mode(self):
        if self.var_source_type.get() == "file":
            self.paste_panel.pack_forget()
            self.file_panel.pack(fill=tk.X, pady=4)
        else:
            self.file_panel.pack_forget()
            self.paste_panel.pack(fill=tk.BOTH, expand=True, pady=2)

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title=f"Chọn tệp {self.title}",
            filetypes=[("C++ / Python / Executable", "*.cpp *.py *.exe"), ("Tất cả tệp", "*.*")],
        )
        if path:
            self.var_filepath.set(path)
            ext = os.path.splitext(path)[1].lower()
            if ext == ".py":
                self.var_lang.set("py")
            elif ext == ".cpp":
                self.var_lang.set("cpp")
            self._log(f"[{self.title}] Đã chọn tệp: {path}", "INFO")

    def _load_file_to_editor(self):
        path = self.var_filepath.get().strip()
        if not path or not os.path.isfile(path):
            messagebox.showwarning("Không tìm thấy tệp", f"Đường dẫn không tồn tại:\n{path}")
            return
        if path.lower().endswith(".exe"):
            messagebox.showinfo("Tệp nhị phân", "Không thể đọc mã nguồn từ file .exe.")
            return
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
            self.txt_code.delete("1.0", tk.END)
            self.txt_code.insert("1.0", content)
            ext = os.path.splitext(path)[1].lower()
            self.var_lang.set("py" if ext == ".py" else "cpp")
            self.var_source_type.set("paste")
            self._toggle_mode()
            self._log(f"[{self.title}] Đã nạp {os.path.basename(path)} vào khung dán.", "INFO")
        except Exception as e:
            messagebox.showerror("Lỗi đọc tệp", str(e))

    def _paste_clipboard(self):
        try:
            clip = self.clipboard_get()
            self.txt_code.delete("1.0", tk.END)
            self.txt_code.insert("1.0", clip)
            self._auto_switch_lang(clip)
        except tk.TclError:
            messagebox.showinfo("Clipboard trống", "Không có nội dung văn bản trong Clipboard.")

    def _clear_editor(self):
        self.txt_code.delete("1.0", tk.END)

    def resolve_source_file(self, work_dir: str, prefix: str) -> str:
        if self.var_source_type.get() == "file":
            path = self.var_filepath.get().strip()
            if not path or not os.path.isfile(path):
                raise FileNotFoundError(f"Không tìm thấy tệp [{self.title}]: {path}")
            return path
        else:
            raw_code = self.txt_code.get("1.0", tk.END).strip()
            if not raw_code:
                raise ValueError(f"Khung nhập code cho [{self.title}] đang trống!")
            self._auto_switch_lang(raw_code)
            ext = ".py" if self.var_lang.get() == "py" else ".cpp"
            temp_src = os.path.join(work_dir, f"{prefix}_pasted{ext}")
            with open(temp_src, "w", encoding="utf-8") as f:
                f.write(raw_code + "\n")
            return temp_src

    def export_state(self) -> dict:
        return {
            "mode": self.var_source_type.get(),
            "filepath": self.var_filepath.get(),
            "lang": self.var_lang.get(),
            "code": self.txt_code.get("1.0", tk.END).rstrip("\n"),
        }

    def import_state(self, data: dict):
        if not data:
            return
        self.var_source_type.set(data.get("mode", "file"))
        self.var_filepath.set(data.get("filepath", self.var_filepath.get()))
        self.var_lang.set(data.get("lang", "cpp"))
        code = data.get("code", "")
        if code:
            self.txt_code.delete("1.0", tk.END)
            self.txt_code.insert("1.0", code)
        self._toggle_mode()


class CPJudgeApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("⚡ CP Judge & Test Generator Studio — Polygon Subtask Edition")
        self.root.geometry("1340x860")
        self.root.minsize(1100, 720)
        self.root.configure(bg=BG_MAIN)

        self.is_running = False
        self.stop_requested = False
        self.help_win = None
        self.test_details = {}
        self.failed_inputs = []

        # Dữ liệu Subtask kiểu Polygon
        self.subtasks = [
            {"id": 1, "tests": 10, "score": 3.0, "policy": "EACH_TEST"},
            {"id": 2, "tests": 10, "score": 7.0, "policy": "COMPLETE_GROUP"},
        ]

        self._setup_styles()
        self._build_ui()
        self._load_config()
        self._refresh_subtask_table()
        self._update_mode_visibility()
        self._check_environment()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure("Main.TFrame", background=BG_MAIN)
        style.configure("Card.TFrame", background=BG_CARD)
        style.configure("Main.TLabel", background=BG_MAIN, foreground=FG_TEXT, font=("Segoe UI", 9))
        style.configure("Card.TLabel", background=BG_CARD, foreground=FG_TEXT, font=("Segoe UI", 9))
        style.configure("CardBold.TLabel", background=BG_CARD, foreground=ACCENT_CYAN, font=("Segoe UI", 9, "bold"))
        style.configure("Title.TLabel", font=("Segoe UI", 14, "bold"), foreground=ACCENT_CYAN, background=BG_MAIN)
        style.configure("Badge.TLabel", font=("Segoe UI", 9, "bold"), foreground=ACCENT_PURPLE, background=BG_MAIN)

        style.configure("Neon.TLabelframe", background=BG_CARD, bordercolor=ACCENT_BLUE, lightcolor=ACCENT_BLUE, darkcolor=BG_CARD)
        style.configure("Neon.TLabelframe.Label", font=("Segoe UI", 10, "bold"), foreground=ACCENT_AMBER, background=BG_MAIN)

        style.configure("Card.TRadiobutton", background=BG_CARD, foreground=FG_TEXT, font=("Segoe UI", 9))
        style.map("Card.TRadiobutton", background=[("active", BG_CARD)], foreground=[("active", ACCENT_CYAN)])

        style.configure("Card.TCheckbutton", background=BG_CARD, foreground=ACCENT_AMBER, font=("Segoe UI", 9, "bold"))
        style.map("Card.TCheckbutton", background=[("active", BG_CARD)], foreground=[("active", ACCENT_CYAN)])

        style.configure("Dark.TEntry", fieldbackground=BG_INPUT, foreground="#38bdf8", insertcolor="#ffffff", bordercolor="#334155")
        style.configure("Dark.TCombobox", fieldbackground=BG_INPUT, foreground="#38bdf8", background="#334155", arrowcolor="#ffffff")

        style.configure("TNotebook", background=BG_CARD, borderwidth=0)
        style.configure("TNotebook.Tab", background="#334155", foreground=FG_TEXT, font=("Segoe UI", 9, "bold"), padding=(10, 5))
        style.map(
            "TNotebook.Tab",
            background=[("selected", ACCENT_BLUE), ("active", "#475569")],
            foreground=[("selected", "#ffffff")],
        )

        style.configure("Green.TButton", background=ACCENT_GREEN, foreground="#ffffff", font=("Segoe UI", 10, "bold"), padding=(12, 7), borderwidth=0)
        style.map("Green.TButton", background=[("active", "#059669"), ("disabled", "#334155")], foreground=[("disabled", "#64748b")])

        style.configure("Amber.TButton", background=ACCENT_AMBER, foreground="#0f172a", font=("Segoe UI", 9, "bold"), padding=(10, 7), borderwidth=0)
        style.map("Amber.TButton", background=[("active", "#d97706"), ("disabled", "#334155")], foreground=[("disabled", "#64748b")])

        style.configure("Red.TButton", background=ACCENT_RED, foreground="#ffffff", font=("Segoe UI", 10, "bold"), padding=(10, 7), borderwidth=0)
        style.map("Red.TButton", background=[("active", "#dc2626"), ("disabled", "#334155")], foreground=[("disabled", "#64748b")])

        style.configure("Blue.TButton", background=ACCENT_BLUE, foreground="#ffffff", font=("Segoe UI", 9, "bold"), padding=(8, 4), borderwidth=0)
        style.map("Blue.TButton", background=[("active", "#2563eb")])

        style.configure("Purple.TButton", background="#8b5cf6", foreground="#ffffff", font=("Segoe UI", 9, "bold"), padding=(8, 4), borderwidth=0)
        style.map("Purple.TButton", background=[("active", "#7c3aed")])

        style.configure("Help.TButton", background="#0ea5e9", foreground="#ffffff", font=("Segoe UI", 11, "bold"), padding=(8, 2), borderwidth=0)
        style.map("Help.TButton", background=[("active", "#0284c7")])

        style.configure("RedSmall.TButton", background="#e11d48", foreground="#ffffff", font=("Segoe UI", 9, "bold"), padding=(8, 4), borderwidth=0)
        style.map("RedSmall.TButton", background=[("active", "#be123c")])

        style.configure("Neon.Horizontal.TProgressbar", troughcolor=BG_INPUT, background=ACCENT_GREEN, bordercolor=BG_CARD, lightcolor=ACCENT_GREEN, darkcolor=ACCENT_GREEN)

        style.configure(
            "Treeview",
            background=BG_INPUT,
            foreground=FG_TEXT,
            fieldbackground=BG_INPUT,
            font=("Consolas" if IS_WIN else "Monospace", 10),
            rowheight=25,
            borderwidth=0,
        )
        style.configure("Treeview.Heading", background="#1e293b", foreground=ACCENT_CYAN, font=("Segoe UI", 9, "bold"), relief=tk.FLAT)
        style.map("Treeview.Heading", background=[("active", "#334155")])
        style.map("Treeview", background=[("selected", "#2563eb")], foreground=[("selected", "#ffffff")])

    def _build_ui(self):
        container = ttk.Frame(self.root, style="Main.TFrame", padding=10)
        container.pack(fill=tk.BOTH, expand=True)

        # Header với icon dấu hỏi nhỏ ở góc phải
        header_box = ttk.Frame(container, style="Main.TFrame")
        header_box.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(header_box, text="⚡ CP JUDGE & TEST GENERATOR STUDIO", style="Title.TLabel").pack(side=tk.LEFT)

        btn_help = ttk.Button(header_box, text="?", width=3, style="Help.TButton", command=self._open_help_window)
        btn_help.pack(side=tk.RIGHT, padx=(8, 0))

        ttk.Label(
            header_box,
            text=f"✦ {'Windows' if IS_WIN else 'Linux'}   ✦ Polygon Subtask   ✦ Prompt AI   ✦ Side-by-side Diff",
            style="Badge.TLabel",
        ).pack(side=tk.RIGHT, pady=(4, 0))

        main_paned = ttk.PanedWindow(container, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True)

        left_col = ttk.Frame(main_paned, style="Main.TFrame")
        right_col = ttk.Frame(main_paned, style="Main.TFrame")
        main_paned.add(left_col, weight=4)
        main_paned.add(right_col, weight=6)

        # Cột trái: Mã nguồn
        src_group = ttk.LabelFrame(left_col, text=" 1. MÃ NGUỒN (CHỌN FILE HOẶC DÁN TRỰC TIẾP) ", style="Neon.TLabelframe", padding=6)
        src_group.pack(fill=tk.BOTH, expand=True, padx=(0, 4))

        self.notebook = ttk.Notebook(src_group)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.widget_gen = SourceInputWidget(self.notebook, "Sinh test (gen)", "gen.cpp", log_callback=self.log)
        self.widget_code = SourceInputWidget(self.notebook, "Code cần chấm (code)", "code.cpp", log_callback=self.log)
        self.widget_solve = SourceInputWidget(self.notebook, "Đáp án chuẩn (solve)", "solve.cpp", log_callback=self.log)

        self.notebook.add(self.widget_code, text=" 💻 Code (code) ")
        self.notebook.add(self.widget_solve, text=" ✅ Chuẩn (solve) ")
        self.notebook.add(self.widget_gen, text=" 🎲 Sinh test (gen) ")

        # Cột phải: Setup (ẩn/hiện theo mode) + Bảng Subtask + Kết quả + Terminal
        cfg_group = ttk.LabelFrame(right_col, text=" 2. THIẾT LẬP CHẾ ĐỘ & CẤU HÌNH BÀI ", style="Neon.TLabelframe", padding=8)
        cfg_group.pack(fill=tk.X, padx=(4, 0), pady=(0, 6))

        self.var_task = tk.StringVar(value="MODUN")
        self.var_ntest = tk.StringVar(value="20")
        self.var_tl = tk.StringVar(value="1000")
        self.var_max_score = tk.StringVar(value="10.0")
        self.var_out_dir = tk.StringVar(value=os.getcwd())
        self.var_mode = tk.StringVar(value="stress_all")
        self.var_use_subtask = tk.BooleanVar(value=False)

        # Hàng chọn chế độ (luôn hiện)
        mode_row = ttk.Frame(cfg_group, style="Card.TFrame")
        mode_row.pack(fill=tk.X, padx=4, pady=(0, 6))
        ttk.Label(mode_row, text="Chế độ:", style="CardBold.TLabel").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Radiobutton(
            mode_row, text="Chấm toàn bộ & Tính điểm", variable=self.var_mode, value="stress_all",
            style="Card.TRadiobutton", command=self._update_mode_visibility
        ).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(
            mode_row, text="Dừng khi gặp lỗi", variable=self.var_mode, value="stress_stop",
            style="Card.TRadiobutton", command=self._update_mode_visibility
        ).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Radiobutton(
            mode_row, text="Sinh bộ test Themis", variable=self.var_mode, value="themis",
            style="Card.TRadiobutton", command=self._update_mode_visibility
        ).pack(side=tk.LEFT)

        # Khung riêng: Tên bài (CHỈ hiện khi chọn Themis)
        self.frame_themis_opts = ttk.Frame(cfg_group, style="Card.TFrame")
        ttk.Label(self.frame_themis_opts, text="Tên bài (Task Themis):", style="CardBold.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        ttk.Entry(self.frame_themis_opts, textvariable=self.var_task, width=18, style="Dark.TEntry").pack(side=tk.LEFT, padx=(0, 14))
        ttk.Label(self.frame_themis_opts, text="Thư mục lưu:", style="CardBold.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        ttk.Entry(self.frame_themis_opts, textvariable=self.var_out_dir, style="Dark.TEntry").pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        ttk.Button(self.frame_themis_opts, text="📁 Chọn...", style="Purple.TButton", command=self._browse_folder).pack(side=tk.LEFT)

        # Khung riêng: Tham số chấm Stress-Test (CHỈ hiện khi không phải Themis)
        self.frame_stress_opts = ttk.Frame(cfg_group, style="Card.TFrame")
        ttk.Label(self.frame_stress_opts, text="TL (ms):", style="CardBold.TLabel").pack(side=tk.LEFT, padx=(0, 4))
        ttk.Entry(self.frame_stress_opts, textvariable=self.var_tl, width=8, style="Dark.TEntry").pack(side=tk.LEFT, padx=(0, 12))

        self.lbl_ntest = ttk.Label(self.frame_stress_opts, text="Số test:", style="CardBold.TLabel")
        self.lbl_ntest.pack(side=tk.LEFT, padx=(0, 4))
        self.entry_ntest = ttk.Entry(self.frame_stress_opts, textvariable=self.var_ntest, width=7, style="Dark.TEntry")
        self.entry_ntest.pack(side=tk.LEFT, padx=(0, 12))

        self.lbl_score_opt = ttk.Label(self.frame_stress_opts, text="Thang điểm:", style="CardBold.TLabel")
        self.lbl_score_opt.pack(side=tk.LEFT, padx=(0, 4))
        self.entry_max_score = ttk.Entry(self.frame_stress_opts, textvariable=self.var_max_score, width=7, style="Dark.TEntry")
        self.entry_max_score.pack(side=tk.LEFT, padx=(0, 14))

        ttk.Checkbutton(
            self.frame_stress_opts, text="Chia Subtask (kiểu Polygon)", variable=self.var_use_subtask,
            style="Card.TCheckbutton", command=self._update_mode_visibility
        ).pack(side=tk.LEFT)

        # ================= BẢNG CHIA SUBTASK KIỂU POLYGON (SỬA TRỰC TIẾP + CHECKBOX) =================
        self.frame_subtask_panel = ttk.LabelFrame(
            cfg_group,
            text=" Groups points policy (Sửa trực tiếp trên dòng | Tick checkbox để chọn nhiều Sub) ",
            style="Neon.TLabelframe",
            padding=6,
        )

        self.sub_canvas_wrap = ttk.Frame(self.frame_subtask_panel, style="Card.TFrame")
        self.sub_canvas_wrap.pack(fill=tk.X, pady=(0, 6))

        self.sub_canvas = tk.Canvas(
            self.sub_canvas_wrap, height=130, bg=BG_INPUT, highlightthickness=1, highlightbackground="#334155"
        )
        self.sub_vsb = ttk.Scrollbar(self.sub_canvas_wrap, orient=tk.VERTICAL, command=self.sub_canvas.yview)
        self.sub_rows_frame = tk.Frame(self.sub_canvas, bg=BG_INPUT)

        self.sub_rows_frame.bind(
            "<Configure>", lambda e: self.sub_canvas.configure(scrollregion=self.sub_canvas.bbox("all"))
        )
        self.sub_canvas_win = self.sub_canvas.create_window((0, 0), window=self.sub_rows_frame, anchor="nw")
        self.sub_canvas.bind(
            "<Configure>", lambda e: self.sub_canvas.itemconfig(self.sub_canvas_win, width=e.width)
        )
        self.sub_canvas.configure(yscrollcommand=self.sub_vsb.set)

        self.sub_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.sub_vsb.pack(side=tk.RIGHT, fill=tk.Y)

        self.var_sub_select_all = tk.BooleanVar(value=False)
        self.sub_row_vars = []

        sub_action_row = ttk.Frame(self.frame_subtask_panel, style="Card.TFrame")
        sub_action_row.pack(fill=tk.X)

        ttk.Button(sub_action_row, text="+ Thêm Sub", style="Green.TButton", command=self._add_subtask).pack(
            side=tk.LEFT, padx=(0, 6)
        )
        ttk.Button(
            sub_action_row, text="🗑 Xóa Sub đã chọn", style="RedSmall.TButton", command=self._delete_checked_subtasks
        ).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(sub_action_row, text="Đổi nhanh Sub đã tick:", style="CardBold.TLabel").pack(side=tk.LEFT, padx=(0, 6))
        self.var_bulk_policy = tk.StringVar(value="COMPLETE_GROUP")
        self.cmb_bulk_policy = ttk.Combobox(
            sub_action_row,
            textvariable=self.var_bulk_policy,
            values=["COMPLETE_GROUP", "EACH_TEST"],
            width=16,
            state="readonly",
            style="Dark.TCombobox",
        )
        self.cmb_bulk_policy.pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(
            sub_action_row, text="Áp dụng", style="Blue.TButton", command=self._apply_bulk_policy_to_checked
        ).pack(side=tk.LEFT)

        # Thanh nút bấm chạy
        ctrl_bar = ttk.Frame(right_col, style="Main.TFrame")
        ctrl_bar.pack(fill=tk.X, padx=(4, 0), pady=(2, 4))

        self.btn_start = ttk.Button(ctrl_bar, text="▶ CHẠY MỚI", style="Green.TButton", command=self.start_task)
        self.btn_start.pack(side=tk.LEFT, padx=(0, 5))

        self.btn_rerun = ttk.Button(ctrl_bar, text="↻ CHẠY LẠI LỖI", style="Amber.TButton", command=self.rerun_failed_tests, state=tk.DISABLED)
        self.btn_rerun.pack(side=tk.LEFT, padx=(0, 5))

        self.btn_stop = ttk.Button(ctrl_bar, text="■ DỪNG", style="Red.TButton", command=self.stop_task, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=(0, 10))

        self.progress = ttk.Progressbar(ctrl_bar, mode="determinate", length=110, style="Neon.Horizontal.TProgressbar")
        self.progress.pack(side=tk.LEFT, padx=(0, 10))

        self.lbl_score = ttk.Label(
            ctrl_bar, text="Điểm: 0.00 / 10.00 (AC: 0/0)", font=("Segoe UI", 11, "bold"), foreground=ACCENT_AMBER, background=BG_MAIN
        )
        self.lbl_score.pack(side=tk.RIGHT)

        # Dòng trạng thái + thống kê thời gian
        stat_bar = ttk.Frame(right_col, style="Main.TFrame")
        stat_bar.pack(fill=tk.X, padx=(4, 0), pady=(0, 4))
        self.lbl_status = ttk.Label(stat_bar, text="Trạng thái: Sẵn sàng", style="Main.TLabel")
        self.lbl_status.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.lbl_time_stats = ttk.Label(
            stat_bar, text="Max: 0.0 ms | Avg: 0.0 ms", font=("Segoe UI", 9, "bold"), foreground=ACCENT_CYAN, background=BG_MAIN
        )
        self.lbl_time_stats.pack(side=tk.RIGHT)

        # Paned dọc: Bảng kết quả + Terminal
        right_paned = ttk.PanedWindow(right_col, orient=tk.VERTICAL)
        right_paned.pack(fill=tk.BOTH, expand=True, padx=(4, 0))

        table_group = ttk.LabelFrame(
            right_paned, text=" 3. BẢNG KẾT QUẢ CHẤM (NHẤP ĐÚP DÒNG LỖI ĐỂ MỞ SIDE-BY-SIDE DIFF) ", style="Neon.TLabelframe", padding=6
        )
        log_group = ttk.LabelFrame(
            right_paned, text=" 4. TERMINAL / NHẬT KÝ BIÊN DỊCH & CẢNH BÁO ", style="Neon.TLabelframe", padding=6
        )
        right_paned.add(table_group, weight=3)
        right_paned.add(log_group, weight=2)

        columns = ("test_id", "subtask", "status", "time_ms", "score", "note")
        self.tree = ttk.Treeview(table_group, columns=columns, show="headings")
        self.tree.heading("test_id", text="Test #")
        self.tree.heading("subtask", text="Subtask")
        self.tree.heading("status", text="Trạng thái")
        self.tree.heading("time_ms", text="Time (ms)")
        self.tree.heading("score", text="Điểm")
        self.tree.heading("note", text="Ghi chú / Chi tiết")

        self.tree.column("test_id", width=75, anchor=tk.CENTER)
        self.tree.column("subtask", width=75, anchor=tk.CENTER)
        self.tree.column("status", width=80, anchor=tk.CENTER)
        self.tree.column("time_ms", width=85, anchor=tk.CENTER)
        self.tree.column("score", width=70, anchor=tk.CENTER)
        self.tree.column("note", width=265, anchor=tk.W)

        self.tree.tag_configure("AC", background="#064e3b", foreground="#6ee7b7")
        self.tree.tag_configure("WA", background="#7f1d1d", foreground="#fca5a5")
        self.tree.tag_configure("TLE", background="#78350f", foreground="#fcd34d")
        self.tree.tag_configure("RTE", background="#581c87", foreground="#e9d5ff")
        self.tree.tag_configure("GEN", background="#0c4a6e", foreground="#7dd3fc")

        sb_y = ttk.Scrollbar(table_group, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb_y.set)
        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb_y.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.bind("<Double-1>", self._on_row_double_click)

        # Terminal
        log_toolbar = ttk.Frame(log_group, style="Card.TFrame")
        log_toolbar.pack(fill=tk.X, pady=(0, 4))
        ttk.Label(log_toolbar, text="Theo dõi biên dịch, cảnh báo ngôn ngữ & lỗi thực thi:", style="Card.TLabel").pack(side=tk.LEFT, padx=4)
        ttk.Button(log_toolbar, text="Xóa log", style="RedSmall.TButton", command=self._clear_log).pack(side=tk.RIGHT)

        log_wrap = ttk.Frame(log_group, style="Card.TFrame")
        log_wrap.pack(fill=tk.BOTH, expand=True)

        self.txt_log = tk.Text(
            log_wrap,
            height=6,
            font=("Consolas" if IS_WIN else "Monospace", 9),
            wrap=tk.WORD,
            bg="#050811",
            fg="#e2e8f0",
            relief=tk.FLAT,
            state=tk.DISABLED,
            padx=8,
            pady=6,
        )
        self.txt_log.tag_configure("INFO", foreground="#38bdf8")
        self.txt_log.tag_configure("OK", foreground="#34d399")
        self.txt_log.tag_configure("WARN", foreground="#fbbf24")
        self.txt_log.tag_configure("ERR", foreground="#f87171")

        log_sb = ttk.Scrollbar(log_wrap, orient=tk.VERTICAL, command=self.txt_log.yview)
        self.txt_log.configure(yscrollcommand=log_sb.set)
        self.txt_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        log_sb.pack(side=tk.RIGHT, fill=tk.Y)

    # ================= ẨN/HIỆN THÔNG MINH THEO MODE =================
    def _update_mode_visibility(self):
        mode = self.var_mode.get()
        is_themis = (mode == "themis")
        use_sub = self.var_use_subtask.get()

        self.frame_themis_opts.pack_forget()
        self.frame_stress_opts.pack_forget()
        self.frame_subtask_panel.pack_forget()

        if is_themis:
            self.frame_themis_opts.pack(fill=tk.X, padx=4, pady=(0, 4))
        else:
            self.frame_stress_opts.pack(fill=tk.X, padx=4, pady=(0, 4))
            if use_sub:
                self.lbl_ntest.pack_forget()
                self.entry_ntest.pack_forget()
                self.lbl_score_opt.pack_forget()
                self.entry_max_score.pack_forget()
                self.frame_subtask_panel.pack(fill=tk.X, padx=4, pady=(2, 2))
            else:
                self.lbl_ntest.pack(side=tk.LEFT, padx=(0, 4))
                self.entry_ntest.pack(side=tk.LEFT, padx=(0, 12))
                self.lbl_score_opt.pack(side=tk.LEFT, padx=(0, 4))
                self.entry_max_score.pack(side=tk.LEFT, padx=(0, 14))

    # ================= QUẢN LÝ BẢNG SUBTASK KIỂU POLYGON =================
    def _refresh_subtask_table(self):
        for w in self.sub_rows_frame.winfo_children():
            w.destroy()
        self.sub_row_vars.clear()

        self.sub_rows_frame.columnconfigure(0, weight=1)
        self.sub_rows_frame.columnconfigure(1, weight=1)
        self.sub_rows_frame.columnconfigure(2, weight=1)
        self.sub_rows_frame.columnconfigure(3, weight=3)
        self.sub_rows_frame.columnconfigure(4, weight=0)

        hdr_bg = "#1e293b"
        hdr_fg = ACCENT_CYAN
        hdr_font = ("Segoe UI", 9, "bold")
        tk.Label(self.sub_rows_frame, text="Name", bg=hdr_bg, fg=hdr_fg, font=hdr_font, pady=4).grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        tk.Label(self.sub_rows_frame, text="Tests", bg=hdr_bg, fg=hdr_fg, font=hdr_font, pady=4).grid(row=0, column=1, sticky="nsew", padx=1, pady=1)
        tk.Label(self.sub_rows_frame, text="Points", bg=hdr_bg, fg=hdr_fg, font=hdr_font, pady=4).grid(row=0, column=2, sticky="nsew", padx=1, pady=1)
        tk.Label(self.sub_rows_frame, text="Points policy", bg=hdr_bg, fg=hdr_fg, font=hdr_font, pady=4).grid(row=0, column=3, sticky="nsew", padx=1, pady=1)
        chk_all = tk.Checkbutton(
            self.sub_rows_frame, variable=self.var_sub_select_all, bg=hdr_bg,
            activebackground=hdr_bg, selectcolor="#02D2F7", command=self._toggle_select_all_subtasks,
        )
        chk_all.grid(row=0, column=4, sticky="nsew", padx=4, pady=1)

        for idx, sub in enumerate(self.subtasks, start=1):
            sub["id"] = idx
            pol_val = "COMPLETE_GROUP" if sub.get("policy") in ("Finish subtask", "COMPLETE_GROUP") else "EACH_TEST"
            sub["policy"] = pol_val

            var_chk = tk.BooleanVar(value=False)
            var_tests = tk.StringVar(value=str(sub["tests"]))
            var_score = tk.StringVar(value=str(sub["score"]))
            var_policy = tk.StringVar(value=pol_val)

            tk.Label(
                self.sub_rows_frame, text=str(idx), bg=BG_INPUT, fg=FG_TEXT,
                font=("Consolas" if IS_WIN else "Monospace", 10, "bold"),
            ).grid(row=idx, column=0, sticky="nsew", padx=1, pady=2)

            ttk.Entry(self.sub_rows_frame, textvariable=var_tests, width=7, justify="center", style="Dark.TEntry").grid(row=idx, column=1, padx=4, pady=2)
            ttk.Entry(self.sub_rows_frame, textvariable=var_score, width=7, justify="center", style="Dark.TEntry").grid(row=idx, column=2, padx=4, pady=2)

            pol_box = tk.Frame(self.sub_rows_frame, bg=BG_INPUT)
            pol_box.grid(row=idx, column=3, sticky="nsew", padx=4, pady=2)

            lbl_pol = tk.Label(
                pol_box, textvariable=var_policy, bg=BG_INPUT,
                fg=ACCENT_GREEN if pol_val == "COMPLETE_GROUP" else ACCENT_AMBER,
                font=("Consolas" if IS_WIN else "Monospace", 9, "bold"),
            )
            lbl_pol.pack(side=tk.LEFT, padx=(4, 6))

            btn_chg = tk.Label(
                pol_box, text="Change?", bg=BG_INPUT, fg=ACCENT_CYAN,
                font=("Segoe UI", 8, "underline"), cursor="hand2",
            )
            btn_chg.pack(side=tk.RIGHT, padx=(4, 4))
            btn_chg.bind("<Button-1>", lambda e, vp=var_policy, lp=lbl_pol: self._toggle_single_row_policy(vp, lp))

            tk.Checkbutton(
                self.sub_rows_frame, variable=var_chk, bg=BG_INPUT,
                activebackground=BG_INPUT, selectcolor="#02D2F7",
            ).grid(row=idx, column=4, padx=4, pady=2)

            self.sub_row_vars.append(
                {"var_chk": var_chk, "var_tests": var_tests, "var_score": var_score, "var_policy": var_policy, "lbl_pol": lbl_pol}
            )

    def _toggle_single_row_policy(self, var_policy: tk.StringVar, lbl_pol: tk.Label):
        if var_policy.get() == "COMPLETE_GROUP":
            var_policy.set("EACH_TEST")
            lbl_pol.config(fg=ACCENT_AMBER)
        else:
            var_policy.set("COMPLETE_GROUP")
            lbl_pol.config(fg=ACCENT_GREEN)
        self._sync_subtasks_from_ui(silent=True)

    def _toggle_select_all_subtasks(self):
        state = self.var_sub_select_all.get()
        for rv in self.sub_row_vars:
            rv["var_chk"].set(state)

    def _sync_subtasks_from_ui(self, silent: bool = False):
        new_list = []
        for idx, rv in enumerate(self.sub_row_vars, start=1):
            try:
                t_val = int(rv["var_tests"].get().strip())
                s_val = float(rv["var_score"].get().strip())
                if t_val <= 0 or s_val < 0:
                    raise ValueError
            except ValueError:
                if not silent:
                    raise ValueError(f"Subtask {idx}: Số test phải là số nguyên > 0 và Điểm >= 0.")
                return
            new_list.append({"id": idx, "tests": t_val, "score": s_val, "policy": rv["var_policy"].get()})
        self.subtasks = new_list

    def _apply_bulk_policy_to_checked(self):
        new_pol = self.var_bulk_policy.get()
        changed = 0
        for rv in self.sub_row_vars:
            if rv["var_chk"].get():
                rv["var_policy"].set(new_pol)
                rv["lbl_pol"].config(fg=ACCENT_GREEN if new_pol == "COMPLETE_GROUP" else ACCENT_AMBER)
                changed += 1
        if changed == 0:
            messagebox.showinfo("Chưa chọn Subtask", "Hãy tick checkbox ít nhất 1 dòng Subtask trước khi bấm Áp dụng.")
        else:
            self._sync_subtasks_from_ui(silent=True)
            self.log(f"Đã đổi nhanh Points policy → {new_pol} cho {changed} Subtask đã chọn.", "OK")

    def _add_subtask(self):
        self._sync_subtasks_from_ui(silent=True)
        self.subtasks.append({"id": len(self.subtasks) + 1, "tests": 10, "score": 2.0, "policy": "COMPLETE_GROUP"})
        self.var_sub_select_all.set(False)
        self._refresh_subtask_table()

    def _delete_checked_subtasks(self):
        self._sync_subtasks_from_ui(silent=True)
        keep = [self.subtasks[i] for i, rv in enumerate(self.sub_row_vars) if not rv["var_chk"].get()]
        if len(keep) == len(self.subtasks):
            messagebox.showinfo("Chưa chọn Subtask", "Hãy tick checkbox các dòng cần xóa.")
            return
        if not keep:
            messagebox.showwarning("Cảnh báo", "Cần giữ lại ít nhất 1 Subtask!")
            return
        self.subtasks = keep
        self.var_sub_select_all.set(False)
        self._refresh_subtask_table()

    # ================= CỬA SỔ HƯỚNG DẪN TỰ TẮT KHI CLICK APP CHÍNH =================
    def _open_help_window(self):
        if self.help_win and self.help_win.winfo_exists():
            self.help_win.lift()
            self.help_win.focus_force()
            return

        win = tk.Toplevel(self.root)
        self.help_win = win
        win.title("Hướng dẫn sử dụng, Code mẫu & Prompt AI — CP Judge Studio")
        win.geometry("860x620")
        win.configure(bg=BG_MAIN)

        def _auto_close_on_app_focus(event):
            if self.help_win and self.help_win.winfo_exists():
                if event.widget == self.root:
                    self._close_help_window()

        self.root.bind("<FocusIn>", _auto_close_on_app_focus, add="+")
        win.protocol("WM_DELETE_WINDOW", self._close_help_window)

        nb = ttk.Notebook(win)
        nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        font_mono = ("Consolas" if IS_WIN else "Monospace", 10)

        tab_guide = ttk.Frame(nb, style="Card.TFrame", padding=10)
        nb.add(tab_guide, text=" 📖 Hướng dẫn dùng ")
        txt_guide = tk.Text(tab_guide, font=("Segoe UI", 10), wrap=tk.WORD, bg=BG_INPUT, fg=FG_TEXT, relief=tk.FLAT, padx=12, pady=10)
        txt_guide.pack(fill=tk.BOTH, expand=True)
        txt_guide.insert(
            "1.0",
            "1. CỬA SỔ HƯỚNG DẪN TỰ ĐÓNG\n"
            "• Khi bạn bấm quay lại cửa sổ app chính, bảng hướng dẫn này sẽ tự động đóng lại.\n\n"
            "2. CHỌN ĐÚNG CHẾ ĐỘ\n"
            "• Chấm toàn bộ & Tính điểm / Dừng khi gặp lỗi: chỉ hiện Time Limit, số test, thang điểm & bảng Subtask.\n"
            "• Sinh bộ test Themis: chỉ hiện Tên bài (Task) và Thư mục lưu bộ test.\n\n"
            "3. BẢNG SUBTASK KIỂU POLYGON\n"
            "• Sửa trực tiếp Số test và Điểm ngay trên từng dòng.\n"
            "• Bấm Change? để đổi nhanh EACH_TEST ⇄ COMPLETE_GROUP.\n"
            "• Tick checkbox để xóa hoặc đổi policy hàng loạt nhiều Subtask cùng lúc.\n"
        )
        txt_guide.config(state=tk.DISABLED)

        tab_gen = ttk.Frame(nb, style="Card.TFrame", padding=10)
        nb.add(tab_gen, text=" 🎲 Code sinh test mẫu ")
        tb_gen = ttk.Frame(tab_gen, style="Card.TFrame")
        tb_gen.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(tb_gen, text="Nạp gen.cpp vào [gen]", style="Green.TButton", command=lambda: self._load_sample_to_gen(SAMPLE_GEN_CPP, "cpp")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(tb_gen, text="Nạp gen_subtask.cpp vào [gen]", style="Amber.TButton", command=lambda: self._load_sample_to_gen(SAMPLE_GEN_SUBTASK_CPP, "cpp")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(tb_gen, text="Nạp gen.py vào [gen]", style="Blue.TButton", command=lambda: self._load_sample_to_gen(SAMPLE_GEN_PY, "py")).pack(side=tk.LEFT)

        txt_gen = tk.Text(tab_gen, font=font_mono, wrap=tk.NONE, bg=BG_INPUT, fg=ACCENT_CYAN, relief=tk.FLAT, padx=10, pady=8)
        txt_gen.pack(fill=tk.BOTH, expand=True)
        txt_gen.insert("1.0", SAMPLE_GEN_CPP + "\n\n" + "=" * 55 + "\n\n" + SAMPLE_GEN_SUBTASK_CPP + "\n\n" + "=" * 55 + "\n\n" + SAMPLE_GEN_PY)
        txt_gen.config(state=tk.DISABLED)

        tab_prompt = ttk.Frame(nb, style="Card.TFrame", padding=10)
        nb.add(tab_prompt, text=" 🤖 Mẫu Prompt AI ")

        tb_p = ttk.Frame(tab_prompt, style="Card.TFrame")
        tb_p.pack(fill=tk.X, pady=(0, 6))
        ttk.Button(tb_p, text="📋 Copy Prompt Full Test", style="Blue.TButton", command=lambda: self._copy_text(AI_PROMPT_FULL, "Full Test")).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(tb_p, text="📋 Copy Prompt Chia Subtask", style="Purple.TButton", command=lambda: self._copy_text(AI_PROMPT_SUBTASK, "Chia Subtask")).pack(side=tk.LEFT)

        txt_p = tk.Text(tab_prompt, font=("Segoe UI", 10), wrap=tk.WORD, bg=BG_INPUT, fg="#fcd34d", relief=tk.FLAT, padx=10, pady=8)
        txt_p.pack(fill=tk.BOTH, expand=True)
        txt_p.insert("1.0", "=== MẪU 1: FULL TEST (KHÔNG CHIA SUBTASK) ===\n\n" + AI_PROMPT_FULL + "\n\n" + "=" * 60 + "\n\n=== MẪU 2: CHIA SUBTASK (KHỚP TOOL) ===\n\n" + AI_PROMPT_SUBTASK)
        txt_p.config(state=tk.DISABLED)

    def _close_help_window(self):
        if self.help_win and self.help_win.winfo_exists():
            self.help_win.destroy()
        self.help_win = None

    def _copy_text(self, text: str, label: str):
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.log(f"Đã sao chép mẫu Prompt AI [{label}] vào Clipboard.", "OK")

    def _load_sample_to_gen(self, code: str, lang: str):
        self.widget_gen.set_code_content(code, lang)
        self.notebook.select(self.widget_gen)
        self.log(f"Đã nạp code sinh test mẫu ({lang.upper()}) vào tab [gen].", "OK")
        self._close_help_window()

    # ================= LOG & STATS =================
    def log(self, message: str, level: str = "INFO"):
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] [{level}] {message}\n"

        def _append():
            self.txt_log.config(state=tk.NORMAL)
            self.txt_log.insert(tk.END, line, level)
            self.txt_log.see(tk.END)
            self.txt_log.config(state=tk.DISABLED)

        self.root.after(0, _append)

    def _clear_log(self):
        self.txt_log.config(state=tk.NORMAL)
        self.txt_log.delete("1.0", tk.END)
        self.txt_log.config(state=tk.DISABLED)

    def _check_environment(self):
        has_gpp = shutil.which("g++") is not None
        has_py = shutil.which(PYTHON_CMD) is not None
        self.log(
            f"Hệ điều hành: {'Windows' if IS_WIN else 'Linux'} | g++ ({'OK' if has_gpp else 'Thiếu'}) | {PYTHON_CMD} ({'OK' if has_py else 'Thiếu'})",
            "OK" if (has_gpp and has_py) else "WARN",
        )

    def _browse_folder(self):
        folder = filedialog.askdirectory(title="Chọn thư mục lưu bộ test Themis")
        if folder:
            self.var_out_dir.set(folder)

    def _set_status(self, text: str):
        self.root.after(0, lambda: self.lbl_status.config(text=f"Trạng thái: {text}"))

    def _set_progress(self, current: int, total: int):
        def _upd():
            self.progress["maximum"] = max(1, total)
            self.progress["value"] = current
        self.root.after(0, _upd)

    def _append_row(self, test_id, subtask_lbl, status, time_ms, score, note, tag):
        def _ins():
            item = self.tree.insert("", tk.END, values=(test_id, subtask_lbl, status, time_ms, score, note), tags=(tag,))
            self.tree.see(item)
        self.root.after(0, _ins)

    def _update_score_label(self, earned: float, max_score: float, ac_count: int, total_run: int):
        color = ACCENT_GREEN if (total_run > 0 and ac_count == total_run) else ACCENT_AMBER
        self.root.after(
            0,
            lambda: self.lbl_score.config(
                text=f"Điểm: {earned:.2f} / {max_score:.2f} (AC: {ac_count}/{total_run})",
                foreground=color,
            ),
        )

    def _update_time_stats(self, max_ms: float, avg_ms: float):
        self.root.after(0, lambda: self.lbl_time_stats.config(text=f"Max: {max_ms:.1f} ms | Avg: {avg_ms:.1f} ms"))

    # ================= BIÊN DỊCH & CHẠY =================
    def _prepare_program(self, filepath: str, work_dir: str, tag_name: str):
        ext = os.path.splitext(filepath)[1].lower()
        name = os.path.basename(filepath)
        if ext == ".cpp":
            if shutil.which("g++") is None:
                raise RuntimeError("Không tìm thấy 'g++' trong PATH!")
            out_name = f"{tag_name}_bin.exe" if IS_WIN else f"{tag_name}_bin"
            exe_path = os.path.join(work_dir, out_name)
            self._set_status(f"Đang biên dịch {name}...")
            self.log(f"Đang biên dịch [{tag_name}] {name}...", "INFO")
            t0 = time.perf_counter()
            res = subprocess.run(
                ["g++", "-O2", filepath, "-o", exe_path],
                capture_output=True,
                text=True,
                creationflags=CREATE_NO_WINDOW if IS_WIN else 0,
            )
            dt_ms = (time.perf_counter() - t0) * 1000.0
            if res.returncode != 0:
                self.log(f"BIÊN DỊCH THẤT BẠI [{tag_name}] ({name}):\n{res.stderr.strip()}", "ERR")
                raise RuntimeError(f"Lỗi biên dịch [{tag_name}] ({name}):\n{res.stderr}")
            if res.stderr.strip():
                self.log(f"Cảnh báo biên dịch [{tag_name}]:\n{res.stderr.strip()}", "WARN")
            self.log(f"Biên dịch XONG [{tag_name}] {name} → {out_name} ({dt_ms:.0f} ms)", "OK")
            return [exe_path]
        elif ext == ".py":
            if shutil.which(PYTHON_CMD) is None:
                raise RuntimeError(f"Không tìm thấy '{PYTHON_CMD}' trong PATH!")
            self.log(f"Dùng {PYTHON_CMD} cho [{tag_name}] {name}", "OK")
            return [PYTHON_CMD, filepath]
        else:
            self.log(f"Chạy trực tiếp binary [{tag_name}] {name}", "OK")
            return [filepath]

    def _run_process(self, cmd_list, stdin_path=None, stdout_path=None, timeout_sec=None):
        fin = open(stdin_path, "rb") if stdin_path else None
        fout = open(stdout_path, "wb") if stdout_path else subprocess.DEVNULL
        try:
            t0 = time.perf_counter()
            popen_kwargs = dict(stdin=fin, stdout=fout, stderr=subprocess.PIPE)
            if IS_WIN:
                popen_kwargs["creationflags"] = CREATE_NO_WINDOW
            else:
                popen_kwargs["preexec_fn"] = os.setsid

            proc = subprocess.Popen(cmd_list, **popen_kwargs)
            try:
                _, stderr_data = proc.communicate(timeout=timeout_sec)
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                if proc.returncode != 0:
                    return "RTE", elapsed_ms, stderr_data.decode("utf-8", errors="ignore")
                return "OK", elapsed_ms, ""
            except subprocess.TimeoutExpired:
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                if IS_WIN:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        creationflags=CREATE_NO_WINDOW,
                    )
                    proc.kill()
                else:
                    try:
                        os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                return "TLE", elapsed_ms, ""
        finally:
            if fin:
                fin.close()
            if fout and fout is not subprocess.DEVNULL:
                fout.close()

    @staticmethod
    def _normalize_tokens(filepath: str):
        if not os.path.isfile(filepath):
            return []
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return f.read().split()

    @staticmethod
    def _read_raw(filepath: str) -> str:
        if not os.path.isfile(filepath):
            return ""
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()

    # ================= LỊCH TEST & TÍNH ĐIỂM SUBTASK =================
    def _build_test_plan(self):
        mode = self.var_mode.get()
        if mode != "themis" and self.var_use_subtask.get():
            self._sync_subtasks_from_ui(silent=False)
            plan = []
            sub_meta = {}
            idx = 1
            total_pts = 0.0
            for sub in self.subtasks:
                sid = sub["id"]
                cnt = int(sub["tests"])
                pts = float(sub["score"])
                pol = sub["policy"]
                sub_meta[sid] = {"tests": cnt, "score": pts, "policy": pol}
                total_pts += pts
                for _ in range(cnt):
                    plan.append((idx, sid, pts / cnt, pol))
                    idx += 1
            return plan, len(plan), total_pts, sub_meta
        else:
            ntest = int(self.var_ntest.get().strip())
            max_score = float(self.var_max_score.get().strip())
            if ntest <= 0 or max_score < 0:
                raise ValueError("Số test phải > 0 và thang điểm >= 0.")
            per = max_score / ntest
            plan = [(i, 1, per, "EACH_TEST") for i in range(1, ntest + 1)]
            sub_meta = {1: {"tests": ntest, "score": max_score, "policy": "EACH_TEST"}}
            return plan, ntest, max_score, sub_meta

    def start_task(self):
        if self.is_running:
            return
        try:
            tl_ms = float(self.var_tl.get().strip())
            if self.var_mode.get() != "themis" and tl_ms <= 0:
                raise ValueError("Time Limit phải > 0.")
            test_plan, ntest, max_score, sub_meta = self._build_test_plan()
        except Exception as e:
            messagebox.showerror("Lỗi cấu hình", str(e))
            return

        out_dir = self.var_out_dir.get().strip() or os.getcwd()
        self.var_out_dir.set(out_dir)
        os.makedirs(out_dir, exist_ok=True)
        self._save_config()

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.test_details.clear()
        self.failed_inputs.clear()

        self.is_running = True
        self.stop_requested = False
        self.btn_start.config(state=tk.DISABLED)
        self.btn_rerun.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        self._set_progress(0, ntest)
        self._update_score_label(0.0, max_score, 0, ntest)
        self._update_time_stats(0.0, 0.0)

        threading.Thread(
            target=self._worker,
            args=(test_plan, sub_meta, tl_ms, max_score, out_dir, self.var_mode.get(), False),
            daemon=True,
        ).start()

    def rerun_failed_tests(self):
        if self.is_running or not self.failed_inputs:
            return
        try:
            tl_ms = float(self.var_tl.get().strip())
        except ValueError:
            return

        out_dir = self.var_out_dir.get().strip() or os.getcwd()
        os.makedirs(out_dir, exist_ok=True)

        for item in self.tree.get_children():
            self.tree.delete(item)
        self.test_details.clear()

        self.is_running = True
        self.stop_requested = False
        self.btn_start.config(state=tk.DISABLED)
        self.btn_rerun.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)

        threading.Thread(
            target=self._worker,
            args=([], {}, tl_ms, 0.0, out_dir, "stress_all", True),
            daemon=True,
        ).start()

    def stop_task(self):
        self.stop_requested = True
        self._set_status("Đang yêu cầu dừng...")
        self.log("Người dùng đã yêu cầu dừng.", "WARN")

    def _worker(self, test_plan, sub_meta, tl_ms: float, max_score: float, out_dir: str, mode: str, is_rerun: bool):
        work_dir = os.path.join(out_dir, "_judge_temp")
        os.makedirs(work_dir, exist_ok=True)
        inp_file = os.path.join(work_dir, "input.txt")
        out_file = os.path.join(work_dir, "output.txt")
        ans_file = os.path.join(work_dir, "answer.txt")

        try:
            if is_rerun:
                code_src = self.widget_code.resolve_source_file(work_dir, "code")
                code_cmd = self._prepare_program(code_src, work_dir, "code")
                self._run_rerun_mode(code_cmd, tl_ms, inp_file, out_file, ans_file)
            else:
                gen_src = self.widget_gen.resolve_source_file(work_dir, "gen")
                solve_src = self.widget_solve.resolve_source_file(work_dir, "solve")
                gen_cmd = self._prepare_program(gen_src, work_dir, "gen")
                solve_cmd = self._prepare_program(solve_src, work_dir, "solve")
                if mode == "themis":
                    self._run_themis_mode(gen_cmd, solve_cmd, test_plan, out_dir, inp_file, ans_file)
                else:
                    code_src = self.widget_code.resolve_source_file(work_dir, "code")
                    code_cmd = self._prepare_program(code_src, work_dir, "code")
                    self._run_stress_mode(
                        gen_cmd, code_cmd, solve_cmd, test_plan, sub_meta, tl_ms, max_score, out_dir, inp_file, out_file, ans_file, mode == "stress_stop"
                    )
        except Exception as e:
            self.log(str(e), "ERR")
            self.root.after(0, lambda err=str(e): messagebox.showerror("Lỗi thực thi", err))
            self._set_status("Lỗi: " + str(e).splitlines()[0])
        finally:
            self.is_running = False
            self.root.after(0, lambda: self.btn_start.config(state=tk.NORMAL))
            self.root.after(0, lambda: self.btn_stop.config(state=tk.DISABLED))
            if self.failed_inputs:
                self.root.after(0, lambda: self.btn_rerun.config(state=tk.NORMAL))

    def _run_rerun_mode(self, code_cmd, tl_ms, inp_file, out_file, ans_file):
        cases = list(self.failed_inputs)
        new_failed = []
        total = len(cases)
        max_pts = sum(c[4] for c in cases)
        earned_total = 0.0
        ac_count = 0
        total_time = 0.0
        max_time = 0.0
        timeout_sec = tl_ms / 1000.0

        for idx, (test_key, sub_id, raw_inp, raw_ans, pts_this) in enumerate(cases, start=1):
            if self.stop_requested:
                break
            self._set_status(f"Đang chạy lại {test_key} ({idx}/{total})...")
            with open(inp_file, "w", encoding="utf-8") as f:
                f.write(raw_inp)
            with open(ans_file, "w", encoding="utf-8") as f:
                f.write(raw_ans)

            status, elapsed_ms, err_msg = self._run_process(code_cmd, stdin_path=inp_file, stdout_path=out_file, timeout_sec=timeout_sec)
            total_time += elapsed_ms
            max_time = max(max_time, elapsed_ms)

            verdict, note, earned_this = "AC", "Đã sửa đúng (AC)", pts_this
            if status == "TLE":
                verdict, note, earned_this = "TLE", f"Quá giờ (> {tl_ms:.0f} ms)", 0.0
            elif status == "RTE":
                verdict, note, earned_this = "RTE", f"Lỗi chạy: {err_msg.strip()[:70]}", 0.0
            elif self._normalize_tokens(out_file) != self._normalize_tokens(ans_file):
                verdict, note, earned_this = "WA", "Vẫn sai kết quả (WA)", 0.0

            if verdict == "AC":
                ac_count += 1
                earned_total += earned_this
            else:
                raw_out = self._read_raw(out_file)
                self.test_details[test_key] = (verdict, raw_inp, raw_out, raw_ans)
                new_failed.append((test_key, sub_id, raw_inp, raw_ans, pts_this))

            self._append_row(test_key, f"Sub {sub_id}", verdict, f"{elapsed_ms:.2f}", f"{earned_this:.2f}", note, verdict)
            self._update_score_label(earned_total, max_pts, ac_count, idx)
            self._update_time_stats(max_time, total_time / idx)
            self._set_progress(idx, total)

        self.failed_inputs = new_failed
        self._set_status(f"Hoàn tất chạy lại {ac_count}/{total} test.")

    def _run_themis_mode(self, gen_cmd, solve_cmd, test_plan, out_dir, inp_file, ans_file):
        task_name = self.var_task.get().strip() or "TASK"
        task_root = os.path.join(out_dir, task_name)
        os.makedirs(task_root, exist_ok=True)
        ntest = len(test_plan)
        total_time = 0.0
        max_time = 0.0

        for i, sub_id, _, _ in test_plan:
            if self.stop_requested:
                return
            self._set_status(f"Đang sinh bộ test Themis: {i}/{ntest}...")
            self._run_process(gen_cmd + [str(i), str(ntest), str(sub_id)], stdout_path=inp_file)
            _, elapsed_ms, _ = self._run_process(solve_cmd, stdin_path=inp_file, stdout_path=ans_file)
            total_time += elapsed_ms
            max_time = max(max_time, elapsed_ms)

            test_folder = os.path.join(task_root, f"Test{i:02d}")
            os.makedirs(test_folder, exist_ok=True)
            shutil.copyfile(inp_file, os.path.join(test_folder, f"{task_name}.INP"))
            shutil.copyfile(ans_file, os.path.join(test_folder, f"{task_name}.OUT"))

            self._append_row(f"Test {i:02d}", f"Sub {sub_id}", "CREATED", f"{elapsed_ms:.1f}", "-", f"{task_name}/Test{i:02d}/", "GEN")
            self._update_time_stats(max_time, total_time / i)
            self._set_progress(i, ntest)

        self.log(f"Hoàn tất xuất {ntest} bộ test Themis tại: {task_root}", "OK")
        self.root.after(0, lambda: messagebox.showinfo("Hoàn tất", f"Đã xuất {ntest} bộ test Themis tại:\n{task_root}"))

    def _run_stress_mode(self, gen_cmd, code_cmd, solve_cmd, test_plan, sub_meta, tl_ms, max_score, out_dir, inp_file, out_file, ans_file, stop_on_fail):
        log_path = os.path.join(out_dir, "wrong_tests_log.txt")
        log_initialized = False

        ntest = len(test_plan)
        ac_count = 0
        total_time = 0.0
        max_time = 0.0
        timeout_sec = tl_ms / 1000.0

        sub_ac_cnt = {sid: 0 for sid in sub_meta}
        sub_fail_flag = {sid: False for sid in sub_meta}

        def _compute_total_earned():
            total = 0.0
            for sid, meta in sub_meta.items():
                if meta["policy"] == "EACH_TEST":
                    total += (meta["score"] / meta["tests"]) * sub_ac_cnt[sid]
                else:
                    if not sub_fail_flag[sid] and sub_ac_cnt[sid] == meta["tests"]:
                        total += meta["score"]
            return total

        for i, sub_id, pts_this, policy in test_plan:
            if self.stop_requested:
                return

            self._set_status(f"Đang chấm Test {i}/{ntest} (Sub {sub_id} - {policy})...")
            self._run_process(gen_cmd + [str(i), str(ntest), str(sub_id)], stdout_path=inp_file)
            status, elapsed_ms, err_msg = self._run_process(code_cmd, stdin_path=inp_file, stdout_path=out_file, timeout_sec=timeout_sec)
            self._run_process(solve_cmd, stdin_path=inp_file, stdout_path=ans_file)

            total_time += elapsed_ms
            max_time = max(max_time, elapsed_ms)

            verdict, note = "AC", "Đáp án chính xác"
            if status == "TLE":
                verdict, note = "TLE", f"Quá giờ (> {tl_ms:.0f} ms)"
            elif status == "RTE":
                verdict, note = "RTE", f"Lỗi chạy: {err_msg.strip()[:70]}"
            elif self._normalize_tokens(out_file) != self._normalize_tokens(ans_file):
                verdict, note = "WA", "Sai kết quả (WA)"

            test_key = f"Test {i:03d}"
            display_pts = f"{pts_this:.2f}" if (verdict == "AC" and policy == "EACH_TEST") else ("WAIT" if verdict == "AC" else "0.00")

            if verdict == "AC":
                ac_count += 1
                sub_ac_cnt[sub_id] += 1
            else:
                sub_fail_flag[sub_id] = True
                raw_inp = self._read_raw(inp_file)
                raw_out = self._read_raw(out_file)
                raw_ans = self._read_raw(ans_file)
                self.test_details[test_key] = (verdict, raw_inp, raw_out, raw_ans)
                self.failed_inputs.append((test_key, sub_id, raw_inp, raw_ans, pts_this))

                mode_write = "w" if not log_initialized else "a"
                log_initialized = True
                with open(log_path, mode_write, encoding="utf-8") as lf:
                    lf.write(f"{test_key} | Sub {sub_id} | {verdict} | {elapsed_ms:.2f}ms | INP: {{{' '.join(raw_inp.split())}}} | OUT: {{{' '.join(raw_out.split())}}} | ANS: {{{' '.join(raw_ans.split())}}}\n")

            self._append_row(test_key, f"Sub {sub_id}", verdict, f"{elapsed_ms:.2f}", display_pts, note, verdict)
            self._update_score_label(_compute_total_earned(), max_score, ac_count, i)
            self._update_time_stats(max_time, total_time / i)
            self._set_progress(i, ntest)

            if verdict != "AC" and stop_on_fail:
                self._set_status(f"Dừng tại {test_key} [{verdict}]. Log: {log_path}")
                return

        final_earned = _compute_total_earned()
        self.log(f"HOÀN TẤT: {ac_count}/{ntest} AC — Tổng điểm: {final_earned:.2f}/{max_score:.2f}", "OK" if ac_count == ntest else "WARN")
        self._set_status(f"Hoàn tất! {ac_count}/{ntest} AC — Điểm: {final_earned:.2f}/{max_score:.2f}")

    # ================= SIDE-BY-SIDE DIFF =================
    def _on_row_double_click(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        test_key = self.tree.item(sel[0], "values")[0]
        if test_key not in self.test_details:
            messagebox.showinfo("Chi tiết test", f"{test_key}: Đạt yêu cầu (AC).")
            return

        verdict, raw_inp, raw_out, raw_ans = self.test_details[test_key]
        popup = tk.Toplevel(self.root)
        popup.title(f"So sánh Side-by-Side Diff — {test_key} [{verdict}]")
        popup.geometry("920x560")
        popup.configure(bg=BG_MAIN)
        font_mono = ("Consolas" if IS_WIN else "Monospace", 10)

        inp_frame = ttk.LabelFrame(popup, text=" INPUT ", style="Neon.TLabelframe", padding=4)
        inp_frame.pack(fill=tk.X, padx=10, pady=(10, 6))
        txt_inp = tk.Text(inp_frame, height=5, font=font_mono, bg=BG_INPUT, fg=ACCENT_CYAN, relief=tk.FLAT, padx=6, pady=4)
        txt_inp.pack(fill=tk.X)
        txt_inp.insert("1.0", raw_inp.strip() or "(trống)")
        txt_inp.config(state=tk.DISABLED)

        diff_pane = ttk.PanedWindow(popup, orient=tk.HORIZONTAL)
        diff_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        out_frame = ttk.LabelFrame(diff_pane, text=" OUTPUT CỦA CODE (Đỏ = Lệch) ", style="Neon.TLabelframe", padding=4)
        ans_frame = ttk.LabelFrame(diff_pane, text=" ANSWER CHUẨN ", style="Neon.TLabelframe", padding=4)
        diff_pane.add(out_frame, weight=1)
        diff_pane.add(ans_frame, weight=1)

        txt_out = tk.Text(out_frame, font=font_mono, bg=BG_INPUT, fg=FG_TEXT, relief=tk.FLAT, padx=6, pady=4)
        txt_ans = tk.Text(ans_frame, font=font_mono, bg=BG_INPUT, fg=FG_TEXT, relief=tk.FLAT, padx=6, pady=4)
        txt_out.pack(fill=tk.BOTH, expand=True)
        txt_ans.pack(fill=tk.BOTH, expand=True)
        txt_out.tag_configure("DIFF", background="#7f1d1d", foreground="#fecaca")
        txt_ans.tag_configure("DIFF", background="#064e3b", foreground="#a7f3d0")

        out_lines = raw_out.splitlines() or ["(trống)"]
        ans_lines = raw_ans.splitlines() or ["(trống)"]
        for i in range(max(len(out_lines), len(ans_lines))):
            ol = out_lines[i] if i < len(out_lines) else ""
            al = ans_lines[i] if i < len(ans_lines) else ""
            tag = ("DIFF",) if ol.split() != al.split() else ()
            txt_out.insert(tk.END, f"{i + 1:3d} | {ol}\n", tag)
            txt_ans.insert(tk.END, f"{i + 1:3d} | {al}\n", tag)
        txt_out.config(state=tk.DISABLED)
        txt_ans.config(state=tk.DISABLED)

    def _save_config(self):
        self._sync_subtasks_from_ui(silent=True)
        cfg = {
            "task": self.var_task.get(),
            "ntest": self.var_ntest.get(),
            "tl": self.var_tl.get(),
            "max_score": self.var_max_score.get(),
            "out_dir": self.var_out_dir.get(),
            "mode": self.var_mode.get(),
            "use_subtask": self.var_use_subtask.get(),
            "subtasks": self.subtasks,
            "gen": self.widget_gen.export_state(),
            "code": self.widget_code.export_state(),
            "solve": self.widget_solve.export_state(),
        }
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _load_config(self):
        if not os.path.isfile(CONFIG_FILE):
            return
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            self.var_task.set(cfg.get("task", "MODUN"))
            self.var_ntest.set(cfg.get("ntest", "20"))
            self.var_tl.set(cfg.get("tl", "1000"))
            self.var_max_score.set(cfg.get("max_score", "10.0"))
            self.var_use_subtask.set(cfg.get("use_subtask", False))
            if isinstance(cfg.get("subtasks"), list) and cfg["subtasks"]:
                self.subtasks = cfg["subtasks"]
            if os.path.isdir(cfg.get("out_dir", "")):
                self.var_out_dir.set(cfg["out_dir"])
            self.var_mode.set(cfg.get("mode", "stress_all"))
            self.widget_gen.import_state(cfg.get("gen"))
            self.widget_code.import_state(cfg.get("code"))
            self.widget_solve.import_state(cfg.get("solve"))
        except Exception:
            pass

    def _on_close(self):
        self._save_config()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = CPJudgeApp(root)
    root.mainloop()