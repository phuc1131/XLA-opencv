from tkinter import Toplevel, Button, RIGHT, Label, Scale, HORIZONTAL, Frame, LabelFrame
import numpy as np
import cv2


class LocAnh(Toplevel):
    def __init__(self, master=None):
        Toplevel.__init__(self, master=master)
        self.title("Bộ Lọc Ảnh Thủ Công (Manual Filtering)")
        self.geometry("350x600")
        self.master = master

        # Lấy ảnh gốc từ chương trình chính (RGB) -> convert sang BGR để xử lý
        self.anh_goc_rgb = self.master.anh_dang_xu_ly
        self.anh_goc = cv2.cvtColor(self.anh_goc_rgb, cv2.COLOR_RGB2BGR)
        self.anh_da_loc = self.anh_goc.copy()

        # --- PHẦN ĐIỀU KHIỂN THAM SỐ ---
        khung_tham_so = Frame(self)
        khung_tham_so.pack(pady=10, fill="x", padx=10)

        Label(khung_tham_so, text="Kích thước nhân (Kernel Size):").pack(anchor="w")
        # Chỉ cho phép số lẻ (3, 5, 7...) để có tâm nhân
        self.thanh_kich_thuoc = Scale(
            khung_tham_so,
            from_=3,
            to_=15,
            resolution=2,          # nhảy 2 một lần -> 3,5,7,...
            orient=HORIZONTAL,
            length=300
        )
        self.thanh_kich_thuoc.set(3)
        self.thanh_kich_thuoc.pack()

        # --- NHÓM 1: LÀM MƯỢT (SMOOTHING) ---
        group_smooth = LabelFrame(self, text="Làm Mượt & Khử Nhiễu", fg="blue", padx=5, pady=5)
        group_smooth.pack(pady=5, padx=10, fill="x")

        self.btn(group_smooth, "Lọc Trung Bình (Mean)", self.loc_trung_binh_thu_cong, "#e1f5fe")
        self.btn(group_smooth, "Lọc Trung Vị (Median)", self.loc_trung_vi_thu_cong, "#e1f5fe")
        self.btn(group_smooth, "Lọc Gauss (Low-pass)", self.loc_gaussian_thu_cong, "#e1f5fe")

        # --- NHÓM 2: THỐNG KÊ (MORPHOLOGICAL) ---
        group_stat = LabelFrame(self, text="Lọc Thống Kê (Min/Max)", fg="brown", padx=5, pady=5)
        group_stat.pack(pady=5, padx=10, fill="x")

        self.btn(group_stat, "Lọc Cực Đại (Max - Dilation)", self.loc_cuc_dai_thu_cong, "#fff3e0")
        self.btn(group_stat, "Lọc Cực Tiểu (Min - Erosion)", self.loc_cuc_tieu_thu_cong, "#fff3e0")

        # --- NHÓM 3: LÀM NÉT (SHARPENING) ---
        group_sharp = LabelFrame(self, text="Làm Nét Ảnh", fg="red", padx=5, pady=5)
        group_sharp.pack(pady=5, padx=10, fill="x")

        self.btn(group_sharp, "Lọc Thông Cao (High-pass)", self.loc_thong_cao_thu_cong, "#ffebee")

        # --- CÁC NÚT TÁC VỤ ---
        khung_tac_vu = Frame(self)
        khung_tac_vu.pack(pady=20, side="bottom", fill="x")

        Button(khung_tac_vu, text="Huỷ bỏ", fg="red",
               command=self.nhan_huy, width=10).pack(side=RIGHT, padx=5)

        Button(khung_tac_vu, text="Áp dụng", fg="green", font=("Arial", 10, "bold"),
               command=self.nhan_ap_dung, width=10).pack(side=RIGHT, padx=5)

        Button(khung_tac_vu, text="Reset", fg="blue",
               command=self.nhan_reset, width=10).pack(side=RIGHT, padx=5)

    # ------------------------------------------------------------------
    # Hàm hỗ trợ tạo nút nhanh
    # ------------------------------------------------------------------
    def btn(self, master, text, command, color):
        Button(master, text=text, command=command, bg=color,
               width=35, pady=2).pack(pady=2)

    # ------------------------------------------------------------------
    # HIỂN THỊ ẢNH RA CANVAS CHÍNH
    # ------------------------------------------------------------------
    def hien_thi(self):
        # Ảnh đang là BGR -> chuyển về RGB để hiển thị
        rgb = cv2.cvtColor(self.anh_da_loc, cv2.COLOR_BGR2RGB)
        self.master.anh_dang_xu_ly = rgb
        if hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.hien_thi_anh()

    # ================================================================
    #           CÁC HÀM XỬ LÝ THỦ CÔNG (MANUAL ALGORITHMS)
    # ================================================================
    def apply_kernel(self, kernel):
        """Hàm chung để áp dụng ma trận nhân chập (convolution)."""
        self.anh_da_loc = cv2.filter2D(self.anh_goc, -1, kernel)
        self.hien_thi()

    def apply_sliding_window_stat(self, k, mode):
        """
        Hàm thủ công tính Min/Max/Median bằng cách trượt cửa sổ.
        Dùng numpy để tối ưu thay vì for chậm.
        """
        pad = k // 2
        img_padded = cv2.copyMakeBorder(
            self.anh_goc,
            pad, pad, pad, pad,
            cv2.BORDER_REPLICATE
        )

        rows, cols = self.anh_goc.shape[:2]
        views = []

        for i in range(k):
            for j in range(k):
                view = img_padded[i:i + rows, j:j + cols]
                views.append(view)

        stack = np.stack(views, axis=-1)  # (H, W, C, K*K)

        if mode == 'median':
            result = np.median(stack, axis=-1)
        elif mode == 'max':
            result = np.max(stack, axis=-1)
        elif mode == 'min':
            result = np.min(stack, axis=-1)
        else:
            return

        self.anh_da_loc = result.astype(np.uint8)
        self.hien_thi()

    # 1. MEAN FILTER
    def loc_trung_binh_thu_cong(self):
        k = self.thanh_kich_thuoc.get()
        kernel = np.ones((k, k), np.float32) / (k * k)
        self.apply_kernel(kernel)

    # 2. MEDIAN FILTER
    def loc_trung_vi_thu_cong(self):
        k = self.thanh_kich_thuoc.get()
        self.apply_sliding_window_stat(k, 'median')

    # 3. GAUSSIAN FILTER
    def loc_gaussian_thu_cong(self):
        k = self.thanh_kich_thuoc.get()
        if k % 2 == 0:
            k += 1
        sigma = k / 3.0

        ax = np.linspace(-(k - 1) / 2., (k - 1) / 2., k)
        xx, yy = np.meshgrid(ax, ax)

        kernel = np.exp(-0.5 * (np.square(xx) + np.square(yy)) / np.square(sigma))
        kernel = kernel / np.sum(kernel)

        self.apply_kernel(kernel)

    # 4. MAX FILTER
    def loc_cuc_dai_thu_cong(self):
        k = self.thanh_kich_thuoc.get()
        self.apply_sliding_window_stat(k, 'max')

    # 5. MIN FILTER
    def loc_cuc_tieu_thu_cong(self):
        k = self.thanh_kich_thuoc.get()
        self.apply_sliding_window_stat(k, 'min')

    # 6. HIGH-PASS FILTER (Làm nét)
    def loc_thong_cao_thu_cong(self):
        kernel = np.array(
            [[0, -1, 0],
             [-1, 5, -1],
             [0, -1, 0]],
            dtype=np.float32
        )
        self.apply_kernel(kernel)

    # ------------------------------------------------------------------
    # Xử lý Áp dụng / Huỷ / Reset
    # ------------------------------------------------------------------
    def nhan_reset(self, e=None):
        # Khôi phục ảnh gốc BGR
        self.anh_da_loc = self.anh_goc.copy()
        self.thanh_kich_thuoc.set(3)
        self.hien_thi()

    def nhan_ap_dung(self, e=None):
        if self.master:
            # Chuyển ảnh đã lọc thành RGB để lưu vào chương trình chính
            final_rgb = cv2.cvtColor(self.anh_da_loc, cv2.COLOR_BGR2RGB)

            # Lưu history để hoàn tác
            if hasattr(self.master, "bo_nho_anh"):
                self.master.bo_nho_anh.append(self.master.anh_dang_xu_ly.copy())
            self.master.anh_dang_xu_ly = final_rgb

            # Xóa stack redo nếu có
            if hasattr(self.master, "chuc_nang_giao_dien") and hasattr(
                    self.master.chuc_nang_giao_dien, "bo_nho_tien"):
                self.master.chuc_nang_giao_dien.bo_nho_tien.clear()

            if hasattr(self.master, "chuc_nang_giao_dien"):
                self.master.chuc_nang_giao_dien.hien_thi_anh()

            self.destroy()

    def nhan_huy(self, e=None):
        # Không áp dụng gì, vẽ lại ảnh hiện tại của chương trình chính
        if self.master and hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.hien_thi_anh()
        self.destroy()
