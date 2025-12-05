from tkinter import Toplevel, Label, Scale, Button, HORIZONTAL
import cv2
import numpy as np


class ChinhSuaAnh(Toplevel):
    def __init__(self, master=None):
        Toplevel.__init__(self, master=master, width=300, height=450)
        self.title("Chỉnh sửa (Biến đổi ảnh)")
        self.resizable(False, False)

        self.da_ap_dung = False
        self.master = master

        # Ảnh trong chương trình chính đang là RGB -> chuyển sang BGR để xử lý
        self.anh_goc = cv2.cvtColor(self.master.anh_dang_xu_ly, cv2.COLOR_RGB2BGR)
        self.anh_dang_xu_ly = self.anh_goc.copy()

        # Từ điển chế độ xử lý
        self.tu_dien_hinh_thai = {
            "isNegative": [False, self.xu_ly_am_ban],      # Ảnh âm bản
            "isLog":      [False, self.xu_ly_log],         # Biến đổi Log
            "isPower":    [False, self.xu_ly_luy_thua],    # Biến đổi Gamma
            "isHistEq":   [False, self.xu_ly_can_bang_hist]# Cân bằng Histogram
        }

        # --- GIAO DIỆN ---

        # 1. Thanh điều chỉnh tham số
        Label(self, text="Độ sáng (Brightness)").place(x=10, y=10)
        self.thanh_do_sang = Scale(self, from_=0.0, to_=2.0,
                                   length=280, resolution=0.1,
                                   orient=HORIZONTAL)
        self.thanh_do_sang.set(1.0)
        self.thanh_do_sang.place(x=10, y=30)

        Label(self, text="Gamma (Dùng cho biến đổi Lũy thừa)").place(x=10, y=70)
        self.thanh_gamma = Scale(self, from_=0.1, to_=5.0,
                                 length=280, resolution=0.1,
                                 orient=HORIZONTAL)
        self.thanh_gamma.set(1.0)
        self.thanh_gamma.place(x=10, y=90)

        # 2. Các nút chức năng biến đổi
        y_btn = 150

        self.nut_am_ban = Button(self, text="Ảnh Âm Bản", width=13)
        self.nut_am_ban.place(x=20, y=y_btn)

        self.nut_log = Button(self, text="Biến đổi Log", width=13)
        self.nut_log.place(x=160, y=y_btn)

        self.nut_luy_thua = Button(self, text="Biến đổi Gamma", width=13)
        self.nut_luy_thua.place(x=20, y=y_btn + 40)

        self.nut_bieu_do = Button(self, text="Cân bằng Hist", width=13)
        self.nut_bieu_do.place(x=160, y=y_btn + 40)

        # 3. Nút điều khiển chung
        y_ctrl = 350
        self.nut_xem_truoc = Button(self, text="Xem trước", width=10, bg="#dddddd")
        self.nut_xem_truoc.place(x=10, y=y_ctrl)

        self.nut_xoa = Button(self, text="Reset", width=10, bg="#ffcccc")
        self.nut_xoa.place(x=100, y=y_ctrl)

        self.nut_ap_dung = Button(self, text="Áp dụng", width=10, bg="#ccffcc")
        self.nut_ap_dung.place(x=190, y=y_ctrl)

        self.nut_huy = Button(self, text="Đóng", width=35)
        self.nut_huy.place(x=20, y=y_ctrl + 40)

        # --- BINDING ---
        self.nut_am_ban.bind("<ButtonRelease>", lambda e: self.kich_hoat("isNegative"))
        self.nut_log.bind("<ButtonRelease>", lambda e: self.kich_hoat("isLog"))
        self.nut_luy_thua.bind("<ButtonRelease>", lambda e: self.kich_hoat("isPower"))
        self.nut_bieu_do.bind("<ButtonRelease>", lambda e: self.kich_hoat("isHistEq"))

        self.nut_xem_truoc.bind("<ButtonRelease>", self.nut_xem_truoc_nhan)
        self.nut_ap_dung.bind("<ButtonRelease>", self.nut_ap_dung_nhan)
        self.nut_xoa.bind("<ButtonRelease>", self.nut_xoa_nhan)
        self.nut_huy.bind("<ButtonRelease>", self.nut_huy_nhan)

    # ------------------------------------------------------------------
    # KÍCH HOẠT / TẮT CÁC CHẾ ĐỘ
    # ------------------------------------------------------------------
    def kich_hoat(self, key):
        # Đảo trạng thái bật/tắt của chức năng khi bấm nút
        self.tu_dien_hinh_thai[key][0] = not self.tu_dien_hinh_thai[key][0]
        # Cập nhật preview luôn
        self.nut_xem_truoc_nhan(None)

    # ------------------------------------------------------------------
    # CÁC HÀM XỬ LÝ ẢNH (BGR)
    # ------------------------------------------------------------------
    def xu_ly_am_ban(self):
        # Ảnh âm bản: s = 255 - r
        self.anh_dang_xu_ly = cv2.bitwise_not(self.anh_dang_xu_ly)

    def xu_ly_log(self):
        # Biến đổi log: s = c * log(1 + r)
        img_float = self.anh_dang_xu_ly.astype(np.float32)
        c = 255 / (np.log(1 + np.max(img_float)) + 1e-5)
        log_image = c * np.log(1 + img_float)
        self.anh_dang_xu_ly = np.clip(log_image, 0, 255).astype(np.uint8)

    def xu_ly_luy_thua(self):
        # Biến đổi Gamma: s = c * r^gamma
        gamma = float(self.thanh_gamma.get())
        if gamma <= 0:
            gamma = 0.1

        table = np.array([((i / 255.0) ** gamma) * 255
                          for i in np.arange(0, 256)]).astype("uint8")
        self.anh_dang_xu_ly = cv2.LUT(self.anh_dang_xu_ly, table)

    def xu_ly_can_bang_hist(self):
        # Cân bằng histogram trên kênh Y của YCrCb
        img_yuv = cv2.cvtColor(self.anh_dang_xu_ly, cv2.COLOR_BGR2YCrCb)
        img_yuv[:, :, 0] = cv2.equalizeHist(img_yuv[:, :, 0])
        self.anh_dang_xu_ly = cv2.cvtColor(img_yuv, cv2.COLOR_YCrCb2BGR)

    # ------------------------------------------------------------------
    # LOGIC CHÍNH
    # ------------------------------------------------------------------
    def nut_xem_truoc_nhan(self, event):
        # 1. Luôn bắt đầu từ ảnh gốc và áp dụng độ sáng trước
        val_sang = float(self.thanh_do_sang.get())
        # convertScaleAbs: alpha = hệ số nhân, beta = cộng thêm
        self.anh_dang_xu_ly = cv2.convertScaleAbs(self.anh_goc, alpha=val_sang, beta=0)

        # 2. Áp dụng các hiệu ứng được chọn
        for key, val in self.tu_dien_hinh_thai.items():
            is_active, func_xu_ly = val
            if is_active:
                func_xu_ly()

        # 3. Hiển thị preview lên canvas chính (RGB)
        rgb_preview = cv2.cvtColor(self.anh_dang_xu_ly, cv2.COLOR_BGR2RGB)
        self.master.anh_dang_xu_ly = rgb_preview
        if hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.hien_thi_anh()

        self.da_ap_dung = True

    def nut_ap_dung_nhan(self, event):
        # Nếu chưa xem trước thì tự tính trước
        if not self.da_ap_dung:
            self.nut_xem_truoc_nhan(None)

        # Ảnh đang là BGR -> convert sang RGB trước khi lưu
        final_rgb = cv2.cvtColor(self.anh_dang_xu_ly, cv2.COLOR_BGR2RGB)
        self.master.anh_dang_xu_ly = final_rgb

        # Lưu vào stack undo
        if hasattr(self.master, "bo_nho_anh"):
            self.master.bo_nho_anh.append(final_rgb.copy())
        if hasattr(self.master, "chuc_nang_giao_dien") and hasattr(
                self.master.chuc_nang_giao_dien, "bo_nho_tien"):
            self.master.chuc_nang_giao_dien.bo_nho_tien.clear()

        if hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.hien_thi_anh()

        self.destroy()

    def nut_huy_nhan(self, event):
        # Không áp dụng, vẽ lại ảnh hiện tại của chương trình chính
        if hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.hien_thi_anh()
        self.destroy()

    def nut_xoa_nhan(self, event):
        # Reset toàn bộ chế độ và tham số về mặc định
        for key in self.tu_dien_hinh_thai:
            self.tu_dien_hinh_thai[key][0] = False

        self.thanh_do_sang.set(1.0)
        self.thanh_gamma.set(1.0)

        self.anh_dang_xu_ly = self.anh_goc.copy()

        # Hiển thị lại ảnh gốc (preview)
        rgb_preview = cv2.cvtColor(self.anh_goc, cv2.COLOR_BGR2RGB)
        self.master.anh_dang_xu_ly = rgb_preview
        if hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.hien_thi_anh()
        self.da_ap_dung = False
