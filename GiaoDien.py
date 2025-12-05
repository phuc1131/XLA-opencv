import tkinter as tk
from tkinter import Frame, Button, Label, Entry, filedialog, Toplevel, messagebox
from LocAnh import LocAnh
from ChinhSuaAnh import ChinhSuaAnh
from PIL import Image, ImageTk
import numpy as np
import cv2


class GiaoDien(Frame):

    def __init__(self, master=None):
        Frame.__init__(self, master=master, bg="#020617", width=220)
        self.pack_propagate(False)  # cố định chiều rộng sidebar

        # ================= SCROLL SIDEBAR =================
        # Scrollbar bên phải, Canvas bên trái (để pack tự chia width, không hardcode)
        self.scrollbar = tk.Scrollbar(self, orient="vertical")
        self.scrollbar.pack(side="right", fill="y")

        self.scroll_canvas = tk.Canvas(
            self,
            bg="#020617",
            highlightthickness=0,
            yscrollcommand=self.scrollbar.set
        )
        self.scroll_canvas.pack(side="left", fill="both", expand=True)

        self.scrollbar.config(command=self.scroll_canvas.yview)

        # Frame chứa tất cả nút nằm trong Canvas
        self.sidebar = tk.Frame(self.scroll_canvas, bg="#020617")
        self.scroll_canvas.create_window((0, 0), window=self.sidebar, anchor="nw")

        # Cập nhật vùng scroll khi nội dung thay đổi
        def update_scroll(event=None):
            self.scroll_canvas.configure(scrollregion=self.scroll_canvas.bbox("all"))

        self.sidebar.bind("<Configure>", update_scroll)

        # ================= CÁC NÚT + Ô NHẬP =================
        # Hàng trên
        self.nut_moi = Button(self.sidebar, text="Mở ảnh",
                              bg="#f59e0b", fg="black", width=18,
                              font=("Arial", 11, "bold"))
        self.nut_luu = Button(self.sidebar, text="Lưu",
                              bg="#2563eb", fg="white", width=18,
                              font=("Arial", 11, "bold"))
        self.nut_luu_thanh = Button(self.sidebar, text="Lưu thành...",
                                    bg="#1d4ed8", fg="white", width=18,
                                    font=("Arial", 11, "bold"))
        self.nut_xoa = Button(self.sidebar, text="Khôi phục",
                              bg="#ef4444", fg="white", width=18,
                              font=("Arial", 11, "bold"))

        # Nhóm chỉnh sửa cơ bản
        self.nut_loc = Button(self.sidebar, text="Lọc",
                              bg="#374151", fg="white", width=18,
                              font=("Arial", 10, "bold"), relief="flat")
        self.nut_chinh_sua = Button(self.sidebar, text="Chỉnh sửa",
                                    bg="#374151", fg="white", width=18,
                                    font=("Arial", 10, "bold"), relief="flat")
        self.nut_ve = Button(self.sidebar, text="Vẽ",
                             bg="#374151", fg="white", width=18,
                             font=("Arial", 10, "bold"), relief="flat")
        self.nut_cat = Button(self.sidebar, text="Cắt",
                              bg="#374151", fg="white", width=18,
                              font=("Arial", 10, "bold"), relief="flat")

        # Nhóm xoay
        self.o_nhap_xoay = Entry(self.sidebar)
        self.nut_xoay = Button(self.sidebar, text="Xoay",
                               bg="#4b5563", fg="white", width=18,
                               font=("Arial", 10, "bold"))
        # ❌ Bỏ nút "Lưu xoay"

        # Nhóm thay đổi kích thước
        self.o_nhap_x_kich_thuoc = Entry(self.sidebar, width=5)
        self.o_nhap_y_kich_thuoc = Entry(self.sidebar, width=5)
        self.nut_thay_doi_kich_thuoc = Button(self.sidebar, text="Đổi kích thước",
                                              bg="#4b5563", fg="white", width=18,
                                              font=("Arial", 10, "bold"))

        # Nhóm hiệu ứng / thêm ảnh dán
        self.nut_them_anh = Button(self.sidebar, text="Thêm ảnh dán",
                                   bg="#ef4444", fg="white", width=18,
                                   font=("Arial", 10, "bold"))

        # Nhóm khác
        self.nut_lat = Button(self.sidebar, text="Lật ảnh",
                              bg="#111827", fg="white", width=18,
                              font=("Arial", 9, "bold"))
        self.nut_tang_tuong_phan = Button(self.sidebar, text="Tăng tương phản",
                                          bg="#111827", fg="white", width=18,
                                          font=("Arial", 9, "bold"))
        self.nut_giam_tuong_phan = Button(self.sidebar, text="Giảm tương phản",
                                          bg="#111827", fg="white", width=18,
                                          font=("Arial", 9, "bold"))

        self.nut_clear_canvas = Button(self.sidebar, text="Clear canvas",
                                       bg="#111827", fg="white", width=18,
                                       font=("Arial", 9, "bold"))

        # Nén ảnh
        self.nhan_nen = Label(self.sidebar, text="Chất lượng (1-100)",
                              font=("Arial", 8, "bold"),
                              bg="#020617", fg="#9ca3af")
        self.o_nhap_chat_luong = Entry(self.sidebar, width=10)
        self.o_nhap_chat_luong.insert(0, "50")
        self.nut_nen = Button(self.sidebar, text="Nén ảnh",
                              bg="#111827", fg="white", width=18,
                              font=("Arial", 9, "bold"))

        # Chèn chữ
        self.nut_chen_chu = Button(self.sidebar, text="Thêm chữ",
                                   bg="#7c3aed", fg="white", width=18,
                                   font=("Arial", 9, "bold"))

        # ================= GÁN SỰ KIỆN =================
        self.nut_moi.bind("<ButtonRelease-1>", self.nut_moi_nhan)
        self.nut_luu.bind("<ButtonRelease-1>", self.nut_luu_nhan)
        self.nut_luu_thanh.bind("<ButtonRelease-1>", self.nut_luu_thanh_nhan)
        self.nut_loc.bind("<ButtonRelease-1>", self.nut_loc_nhan)
        self.nut_chinh_sua.bind("<ButtonRelease-1>", self.nut_chinh_sua_nhan)
        self.nut_xoa.bind("<ButtonRelease-1>", self.nut_xoa_nhan)
        self.nut_ve.bind("<ButtonRelease-1>", self.nut_ve_nhan)
        self.nut_cat.bind("<ButtonRelease-1>", self.nut_cat_nhan)
        self.nut_xoay.bind("<ButtonRelease-1>", self.nut_xoay_nhan)
        self.nut_thay_doi_kich_thuoc.bind("<ButtonRelease-1>", self.nut_thay_doi_kich_thuoc_nhan)
        self.nut_them_anh.bind("<ButtonRelease-1>", self.nut_them_anh_nhan)
        self.nut_lat.bind("<ButtonRelease-1>", self.nut_lat_nhan)
        self.nut_tang_tuong_phan.bind("<ButtonRelease-1>", self.nut_tang_tuong_phan_nhan)
        self.nut_giam_tuong_phan.bind("<ButtonRelease-1>", self.nut_giam_tuong_phan_nhan)
        self.nut_clear_canvas.bind("<ButtonRelease-1>", self.nut_clear_canvas_nhan)
        self.nut_nen.bind("<ButtonRelease-1>", self.nut_nen_nhan)
        self.nut_chen_chu.bind("<ButtonRelease-1>", self.nut_chen_chu_nhan)

        # ================= PHÍM TẮT UNDO / REDO =================
        if self.master is not None:
            self.master.bind_all("<Control-z>", self.phim_hoan_tac)
            self.master.bind_all("<Control-y>", self.phim_lam_lai)

        # ================= LAYOUT CỘT BÊN TRÁI =================
        self._tao_layout_sidebar()

    # ------------------------------------------------------------------
    # LAYOUT
    # ------------------------------------------------------------------
    def _add_section_label(self, text):
        lbl = tk.Label(self.sidebar, text=text, bg="#020617", fg="#9ca3af",
                       font=("Arial", 9, "bold"), anchor="w")
        lbl.pack(fill="x", padx=10, pady=(16, 4))
        return lbl

    def _tao_layout_sidebar(self):
        # nhóm 1: mở / lưu
        self.nut_moi.pack(fill="x", padx=10, pady=(10, 4))
        self.nut_luu.pack(fill="x", padx=10, pady=4)
        self.nut_luu_thanh.pack(fill="x", padx=10, pady=4)
        self.nut_xoa.pack(fill="x", padx=10, pady=(10, 4))
        self.nut_clear_canvas.pack(fill="x", padx=10, pady=(4, 10))

        # nhóm 2: chỉnh sửa
        self._add_section_label("— Chỉnh sửa —")
        for btn in (self.nut_loc, self.nut_chinh_sua, self.nut_ve, self.nut_cat):
            btn.pack(fill="x", padx=10, pady=3)

        # nhóm 3: xoay
        lbl_goc = tk.Label(self.sidebar, text="Góc xoay",
                        bg="#020617", fg="white", anchor="w")
        lbl_goc.pack(fill="x", padx=10, pady=(14, 2))
        self.o_nhap_xoay.pack(fill="x", padx=10, pady=2)
        self.nut_xoay.pack(fill="x", padx=10, pady=2)

        # nhóm 4: thay đổi kích thước
        lbl_size = tk.Label(self.sidebar, text="Size X, Y",
                            bg="#020617", fg="white", anchor="w")
        lbl_size.pack(fill="x", padx=10, pady=(14, 2))

        size_frame = tk.Frame(self.sidebar, bg="#020617")
        size_frame.pack(fill="x", padx=10, pady=2)

        tk.Label(size_frame, text="X", bg="#020617", fg="#9ca3af").pack(side="left")
        self.o_nhap_x_kich_thuoc.pack(in_=size_frame, side="left", padx=(4, 8))
        tk.Label(size_frame, text="Y", bg="#020617", fg="#9ca3af").pack(side="left")
        self.o_nhap_y_kich_thuoc.pack(in_=size_frame, side="left", padx=(4, 0))

        self.nut_thay_doi_kich_thuoc.pack(fill="x", padx=10, pady=4)

        # nhóm 5: hiệu ứng
        self._add_section_label("— Hiệu ứng —")
        self.nut_them_anh.pack(fill="x", padx=10, pady=4)
        # 👇 Đẩy "Thêm chữ" lên ngay dưới "Thêm ảnh dán"
        self.nut_chen_chu.pack(fill="x", padx=10, pady=4)

        # nhóm 6: khác
        self._add_section_label("— Khác —")
        self.nut_lat.pack(fill="x", padx=10, pady=2)
        self.nut_tang_tuong_phan.pack(fill="x", padx=10, pady=2)
        self.nut_giam_tuong_phan.pack(fill="x", padx=10, pady=2)

        # nén ảnh + chất lượng
        self.nhan_nen.pack(fill="x", padx=10, pady=(8, 2))
        self.o_nhap_chat_luong.pack(fill="x", padx=10, pady=(0, 2))
        self.nut_nen.pack(fill="x", padx=10, pady=(0, 10))


    # ------------------------------------------------------------------
    # HỖ TRỢ
    # ------------------------------------------------------------------
    def kiem_tra_trang_thai(self):
        if self.master.anh_dang_xu_ly is None:
            messagebox.showwarning("Chưa có ảnh", "Vui lòng mở một ảnh trước.")
            return False
        return True

    # ------------------------------------------------------------------
    # PHÍM TẮT UNDO / REDO
    # ------------------------------------------------------------------
    def phim_hoan_tac(self, event):
        if hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.hoi_quay_anh()

    def phim_lam_lai(self, event):
        if hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.tien_anh()

    # ------------------------------------------------------------------
    # SỰ KIỆN NÚT
    # ------------------------------------------------------------------
    def nut_moi_nhan(self, event):
        ten = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp *.tif *.tiff"),
                       ("All files", "*.*")]
        )
        if ten:
            img_bgr = cv2.imread(ten)
            if img_bgr is None:
                messagebox.showerror("Lỗi", "Không mở được ảnh.")
                return
            img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
            self.master.ten_tap_tin = ten
            self.master.anh_goc = img_rgb.copy()
            self.master.anh_dang_xu_ly = img_rgb.copy()
            self.master.bo_nho_anh.clear()
            self.master.bo_nho_anh.append(img_rgb.copy())
            self.master.chuc_nang_giao_dien.bo_nho_tien.clear()
            self.master.chuc_nang_giao_dien.hien_thi_anh()

            # cập nhật size gợi ý
            h, w = img_rgb.shape[:2]
            self.o_nhap_x_kich_thuoc.delete(0, tk.END)
            self.o_nhap_y_kich_thuoc.delete(0, tk.END)
            self.o_nhap_x_kich_thuoc.insert(0, str(w))
            self.o_nhap_y_kich_thuoc.insert(0, str(h))

    def nut_luu_nhan(self, event):
        if not self.kiem_tra_trang_thai():
            return
        if not self.master.ten_tap_tin:
            return self.nut_luu_thanh_nhan(event)
        img_bgr = cv2.cvtColor(self.master.anh_dang_xu_ly, cv2.COLOR_RGB2BGR)
        cv2.imwrite(self.master.ten_tap_tin, img_bgr)

    def nut_luu_thanh_nhan(self, event):
        if not self.kiem_tra_trang_thai():
            return
        ten = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"),
                       ("JPEG", "*.jpg;*.jpeg"),
                       ("All files", "*.*")]
        )
        if ten:
            img_bgr = cv2.cvtColor(self.master.anh_dang_xu_ly, cv2.COLOR_RGB2BGR)
            cv2.imwrite(ten, img_bgr)
            self.master.ten_tap_tin = ten

    def nut_loc_nhan(self, event):
        if self.kiem_tra_trang_thai():
            self.master.khung_loc = LocAnh(master=self.master)
            self.master.khung_loc.grab_set()

    def nut_chinh_sua_nhan(self, event):
        if self.kiem_tra_trang_thai():
            self.master.khung_chinh_sua = ChinhSuaAnh(master=self.master)
            self.master.khung_chinh_sua.grab_set()

    def nut_xoa_nhan(self, event):
        if self.kiem_tra_trang_thai() and self.master.anh_goc is not None:
            self.master.bo_nho_anh.clear()
            self.master.chuc_nang_giao_dien.bo_nho_tien.clear()
            self.master.anh_dang_xu_ly = self.master.anh_goc.copy()
            self.master.chuc_nang_giao_dien.hien_thi_anh()
            self.master.bo_nho_anh.append(self.master.anh_goc.copy())

    def nut_ve_nhan(self, event):
        if self.kiem_tra_trang_thai():
            self.master.chuc_nang_giao_dien.kich_hoat_ve()

    def nut_cat_nhan(self, event):
        if self.kiem_tra_trang_thai():
            self.master.chuc_nang_giao_dien.kich_hoat_cat()

    def nut_xoay_nhan(self, event):
        if not self.kiem_tra_trang_thai():
            return
        try:
            goc = float(self.o_nhap_xoay.get())
        except ValueError:
            messagebox.showerror("Lỗi", "Vui lòng nhập số cho góc xoay.")
            return
        self.master.chuc_nang_giao_dien.xoay(goc)

    def nut_thay_doi_kich_thuoc_nhan(self, event):
        if not self.kiem_tra_trang_thai():
            return

        top = Toplevel(self)
        top.title("Đổi kích thước ảnh")

        h, w = self.master.anh_dang_xu_ly.shape[:2]

        tk.Label(top, text="Chiều rộng (X - width):").grid(
            row=0, column=0, sticky="w", padx=5, pady=5)
        entry_w = tk.Entry(top, width=10)
        entry_w.grid(row=0, column=1, padx=5, pady=5)
        entry_w.insert(0, str(w))

        tk.Label(top, text="Chiều cao (Y - height):").grid(
            row=1, column=0, sticky="w", padx=5, pady=5)
        entry_h = tk.Entry(top, width=10)
        entry_h.grid(row=1, column=1, padx=5, pady=5)
        entry_h.insert(0, str(h))

        tk.Label(top, text="(Có thể bỏ trống 1 chiều để giữ tỉ lệ)").grid(
            row=2, column=0, columnspan=2, sticky="w", padx=5, pady=2
        )

        def apply_resize():
            x = entry_w.get()
            y = entry_h.get()
            self.master.chuc_nang_giao_dien.thay_doi_kich_thuoc(x, y)
            top.destroy()

        tk.Button(top, text="Đổi kích thước", bg="#16a34a", fg="white",
                  command=apply_resize).grid(row=3, column=0, columnspan=2, pady=10)

    def nut_them_anh_nhan(self, event):
        if not self.kiem_tra_trang_thai():
            return
        ten = filedialog.askopenfilename(
            filetypes=[("Image files", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff"),
                       ("All files", "*.*")]
        )
        if not ten:
            return
        anh = cv2.imread(ten, cv2.IMREAD_UNCHANGED)
        if anh is None:
            messagebox.showerror("Lỗi", "Không mở được ảnh dán.")
            return
        if anh.shape[2] == 3:
            anh = cv2.cvtColor(anh, cv2.COLOR_BGR2RGBA)
        else:
            anh = cv2.cvtColor(anh, cv2.COLOR_BGRA2RGBA)
        self.master.ten_tap_tin_anh_them = ten
        self.master.anh_them = anh.copy()
        self.master.chuc_nang_giao_dien.kich_hoat_dan()

    def nut_lat_nhan(self, event):
        if self.kiem_tra_trang_thai():
            self.master.chuc_nang_giao_dien.lat_anh()

    def nut_tang_tuong_phan_nhan(self, event):
        if self.kiem_tra_trang_thai():
            self.master.chuc_nang_giao_dien.tang_tuong_phan()

    def nut_giam_tuong_phan_nhan(self, event):
        if self.kiem_tra_trang_thai():
            self.master.chuc_nang_giao_dien.tang_tuong_phan(factor=0.7)

    def nut_clear_canvas_nhan(self, event):
        self.master.anh_dang_xu_ly = None
        self.master.chuc_nang_giao_dien.xoa_canvas()

    def nut_nen_nhan(self, event):
        if not self.kiem_tra_trang_thai():
            return
        try:
            q = int(self.o_nhap_chat_luong.get())
        except ValueError:
            messagebox.showerror("Lỗi", "Chất lượng phải là số 1–100.")
            return
        if not (1 <= q <= 100):
            messagebox.showerror("Lỗi", "Chất lượng phải trong khoảng 1–100.")
            return

        img = self.master.anh_dang_xu_ly
        img_bgr = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), q]
        result, encimg = cv2.imencode('.jpg', img_bgr, encode_param)
        if not result:
            messagebox.showerror("Lỗi", "Không nén được ảnh.")
            return
        decimg = cv2.imdecode(encimg, 1)
        self.master.anh_dang_xu_ly = cv2.cvtColor(decimg, cv2.COLOR_BGR2RGB)
        self.master.chuc_nang_giao_dien.hien_thi_anh()
        self.master.bo_nho_anh.append(self.master.anh_dang_xu_ly.copy())
        self.master.chuc_nang_giao_dien.bo_nho_tien.clear()

    def nut_chen_chu_nhan(self, event):
        """
        Bấm 'Thêm chữ':
        - Mở tag công cụ chữ (ChucNangGiaoDien.mo_hop_thoai_text)
        - Sau khi Áp dụng: chữ đi theo chuột, click để in lên ảnh.
        """
        if not self.kiem_tra_trang_thai():
            return
        if hasattr(self.master, "chuc_nang_giao_dien"):
            self.master.chuc_nang_giao_dien.mo_hop_thoai_text()
        else:
            messagebox.showerror("Lỗi", "Chưa khởi tạo ChucNangGiaoDien.")
