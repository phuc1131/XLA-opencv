import tkinter as tk
from GiaoDien import GiaoDien
from ChucNangGiaoDien import ChucNangGiaoDien


class Chinh(tk.Tk):
    def __init__(self):
        super().__init__()

        # Các biến lưu trữ thông tin ảnh
        self.ten_tap_tin = ""             # đường dẫn ảnh hiện tại
        self.ten_tap_tin_anh_them = ""    # đường dẫn ảnh dán
        self.anh_goc = None               # ảnh gốc (numpy RGB)
        self.anh_dang_xu_ly = None        # ảnh đang hiển thị / chỉnh sửa
        self.anh_dang_xoay = None         # ảnh ở chế độ xoay
        self.anh_them = None              # ảnh dán (RGBA)
        self.bo_nho_anh = []              # stack undo
        self.dang_ve = False              # đang ở chế độ vẽ
        self.dang_cat = False             # đang ở chế độ cắt
        self.dang_dan = False             # đang ở chế độ dán ảnh
        self.so_hang, self.so_cot = None, None
        self.khung_loc = None             # cửa sổ lọc ảnh (LocAnh)
        self.khung_chinh_sua = None       # cửa sổ chỉnh sửa (ChinhSuaAnh)
        self.khung_phat_hien_bien = None  # nếu sau này bạn thêm

        # Cửa sổ chính
        self.title("Image Editor - OpenCV + Tkinter")
        self.geometry("1280x720")

        # Layout: chia 2 phần, thanh công cụ bên trái và vùng chỉnh sửa bên phải
        self.giao_dien = GiaoDien(master=self)
        self.chuc_nang_giao_dien = ChucNangGiaoDien(master=self)

        # Dùng grid để chia cột
        self.columnconfigure(0, weight=0)   # cột sidebar cố định
        self.columnconfigure(1, weight=1)   # cột vùng chỉnh sửa nở ra
        self.rowconfigure(0, weight=1)

        self.giao_dien.grid(row=0, column=0, sticky="nsw")
        self.chuc_nang_giao_dien.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)


if __name__ == "__main__":
    app = Chinh()
    app.mainloop()
