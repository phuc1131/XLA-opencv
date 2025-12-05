from tkinter import (
    Frame, Canvas, CENTER, ROUND,
    Toplevel, Label, Entry, Button,
    Scale, HORIZONTAL, Radiobutton, StringVar
)
from tkinter import messagebox
from tkinter import colorchooser
import tkinter.ttk as ttk

import numpy as np
from PIL import Image, ImageTk, ImageEnhance, ImageDraw, ImageFont
import cv2


class ChucNangGiaoDien(Frame):
    def __init__(self, master=None):
        Frame.__init__(self, master=master, bg="black")
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Canvas hiển thị ảnh
        self.canvas = Canvas(self, bg="gray20", highlightthickness=0)
        self.canvas.grid(row=0, column=0, sticky="nsew")

        self.anh_hien_thi = None   # ImageTk PhotoImage
        self.ti_le = 1.0           # tỉ lệ canvas -> ảnh
        self.offset_x = 0          # offset để căn ảnh
        self.offset_y = 0

        # Zoom
        self.zoom = 1.0
        self._keep_offset = False  # dùng khi zoom/pan để không bị recenter

        # Biến cho vẽ
        self.x = 0
        self.y = 0

        # Tool vẽ
        self.ve_mau = (255, 0, 0)    # đỏ
        self.ve_do_day = 3
        self.ve_cong_cu = "pen"      # "pen" hoặc "eraser"
        self.draw_tool_window = None
        self.ve_tool_var = StringVar(value="pen")
        self.img_before_stroke = None  # lưu ảnh trước khi tẩy

        # Biến cho cắt
        self.cat_bat_dau_x = 0
        self.cat_bat_dau_y = 0
        self.cat_ket_thuc_x = 0
        self.cat_ket_thuc_y = 0
        self.hinh_chu_nhat_cat = None

        # Stack redo
        self.bo_nho_tien = []

        # Pan bằng chuột phải
        self.pan_start_x = 0
        self.pan_start_y = 0
        self.pan_orig_offset_x = 0
        self.pan_orig_offset_y = 0

        # Preview ảnh dán
        self.sticker_scale = 1.0                 # scale khi dán lên ảnh
        self.STICKER_PREVIEW_SIZE = 120          # khung preview cố định
        self.sticker_preview_photo = None        # giữ reference PhotoImage

        # Text tool
        self.text_tool_window = None
        self.text_mode_active = False
        self.text_content = ""
        self.text_color = (255, 255, 255)
        self.text_font_path = None
        self.text_font_size = 32
        self.text_angle = 0.0
        self.text_pil_img = None      # ảnh RGBA chữ (PIL)
        self.text_rgba = None         # ảnh RGBA chữ (numpy)
        self.text_preview_photo = None
        self.text_current_ix = 0
        self.text_current_iy = 0
        self.text_font_var = StringVar(value="Arial")  # dùng tên hiển thị

        # Binding mặc định
        self.canvas.bind("<Configure>", self._on_resize_canvas)
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind("<ButtonPress-3>", self.bat_dau_keo)
        self.canvas.bind("<B3-Motion>", self.keo_anh)

    # ------------------------------------------------------------------
    # LỊCH SỬ
    # ------------------------------------------------------------------
    def luu_lich_su(self):
        if hasattr(self.master, "anh_dang_xu_ly") and self.master.anh_dang_xu_ly is not None:
            self.master.bo_nho_anh.append(self.master.anh_dang_xu_ly.copy())
            if len(self.master.bo_nho_anh) > 50:
                self.master.bo_nho_anh.pop(0)

    # ------------------------------------------------------------------
    # HIỂN THỊ ẢNH
    # ------------------------------------------------------------------
    def _on_resize_canvas(self, event):
        if getattr(self.master, "anh_dang_xu_ly", None) is not None:
            self._keep_offset = True
            self.hien_thi_anh()

    def hien_thi_anh(self):
        self.canvas.delete("all")
        img_np = getattr(self.master, "anh_dang_xu_ly", None)
        if img_np is None:
            return

        c_w = self.canvas.winfo_width()
        c_h = self.canvas.winfo_height()
        if c_w <= 1 or c_h <= 1:
            c_w, c_h = 800, 600

        h, w = img_np.shape[:2]

        base_scale = min(c_w / w, c_h / h)
        if base_scale <= 0:
            base_scale = 1.0

        actual_scale = base_scale * self.zoom
        if actual_scale <= 0:
            actual_scale = 1.0

        self.ti_le = 1.0 / actual_scale

        new_w = int(w * actual_scale)
        new_h = int(h * actual_scale)

        img_pil = Image.fromarray(img_np)
        img_pil = img_pil.resize((new_w, new_h), Image.LANCZOS)
        self.anh_hien_thi = ImageTk.PhotoImage(img_pil)

        if not self._keep_offset:
            self.offset_x = (c_w - new_w) // 2
            self.offset_y = (c_h - new_h) // 2
        self._keep_offset = False

        self.canvas.create_image(
            self.offset_x + new_w // 2,
            self.offset_y + new_h // 2,
            image=self.anh_hien_thi,
            anchor=CENTER
        )

        # Preview ảnh dán nếu đang dán
        if getattr(self.master, "dang_dan", False) and getattr(self.master, "anh_them", None) is not None:
            self.ve_preview_anh_them()

    def xoa_canvas(self):
        self.canvas.delete("all")
        self.sticker_preview_photo = None

    # ------------------------------------------------------------------
    # ZOOM (chỉ ảnh nền)
    # ------------------------------------------------------------------
    def _on_mouse_wheel(self, event):
        if getattr(self.master, "anh_dang_xu_ly", None) is None or self.ti_le == 0:
            return

        ix = (event.x - self.offset_x) * self.ti_le
        iy = (event.y - self.offset_y) * self.ti_le

        factor = 1.1 if event.delta > 0 else 0.9
        new_zoom = max(0.2, min(5.0, self.zoom * factor))

        img_np = self.master.anh_dang_xu_ly
        h, w = img_np.shape[:2]
        c_w = self.canvas.winfo_width()
        c_h = self.canvas.winfo_height()
        if c_w <= 1 or c_h <= 1:
            return

        base_scale = min(c_w / w, c_h / h)
        if base_scale <= 0:
            base_scale = 1.0

        new_scale = base_scale * new_zoom
        if new_scale <= 0:
            return
        new_ti_le = 1.0 / new_scale

        new_offset_x = event.x - ix / new_ti_le
        new_offset_y = event.y - iy / new_ti_le

        self.zoom = new_zoom
        self.ti_le = new_ti_le
        self.offset_x = new_offset_x
        self.offset_y = new_offset_y
        self._keep_offset = True
        self.hien_thi_anh()

    # ------------------------------------------------------------------
    # PAN
    # ------------------------------------------------------------------
    def bat_dau_keo(self, event):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return
        self.pan_start_x = event.x
        self.pan_start_y = event.y
        self.pan_orig_offset_x = self.offset_x
        self.pan_orig_offset_y = self.offset_y

    def keo_anh(self, event):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return
        dx = event.x - self.pan_start_x
        dy = event.y - self.pan_start_y
        self.offset_x = self.pan_orig_offset_x + dx
        self.offset_y = self.pan_orig_offset_y + dy
        self._keep_offset = True
        self.hien_thi_anh()

    # ------------------------------------------------------------------
    # CỬA SỔ CÔNG CỤ VẼ
    # ------------------------------------------------------------------
    def _hex_to_rgb(self, hex_color):
        hex_color = hex_color.lstrip("#")
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def mo_hop_thoai_ve(self):
        if self.draw_tool_window is not None and self.draw_tool_window.winfo_exists():
            self.draw_tool_window.lift()
            self.draw_tool_window.attributes("-topmost", True)
            self.draw_tool_window.after(10, lambda: self.draw_tool_window.attributes("-topmost", True))
            return

        top = Toplevel(self)
        top.title("Công cụ vẽ")
        top.resizable(False, False)
        top.attributes("-topmost", True)
        self.draw_tool_window = top

        Label(top, text="Màu bút:").grid(row=0, column=0, padx=5, pady=5, sticky="w")

        palette_frame = Frame(top)
        palette_frame.grid(row=0, column=1, columnspan=6, padx=5, pady=5, sticky="w")

        colors = ["#000000", "#ff0000", "#00ff00",
                  "#0000ff", "#ffff00", "#00ffff", "#ff00ff"]

        def make_color_btn(col):
            def _set_color():
                self.ve_mau = self._hex_to_rgb(col)
            b = Button(palette_frame, bg=col, width=2, command=_set_color, relief="flat")
            b.pack(side="left", padx=2)

        for c in colors:
            make_color_btn(c)

        def chon_mau_tu_do():
            color = colorchooser.askcolor()[0]
            if color:
                r, g, b = map(int, color)
                self.ve_mau = (r, g, b)

        Button(top, text="Chọn màu...", command=chon_mau_tu_do).grid(
            row=0, column=7, padx=5, pady=5
        )

        Label(top, text="Độ dày nét:").grid(row=1, column=0, padx=5, pady=5, sticky="w")

        def on_thickness_change(val):
            try:
                self.ve_do_day = float(val)
            except ValueError:
                self.ve_do_day = 3.0

        thickness_scale = Scale(
            top, from_=1, to=30, orient=HORIZONTAL,
            length=200, command=on_thickness_change
        )
        thickness_scale.set(self.ve_do_day)
        thickness_scale.grid(row=1, column=1, columnspan=7, padx=5, pady=5, sticky="w")

        Label(top, text="Công cụ:").grid(row=2, column=0, padx=5, pady=5, sticky="w")

        def on_tool_change():
            self.ve_cong_cu = self.ve_tool_var.get()

        pen_rb = Radiobutton(
            top, text="Bút vẽ", variable=self.ve_tool_var,
            value="pen", command=on_tool_change
        )
        pen_rb.grid(row=2, column=1, padx=5, pady=5, sticky="w")

        eraser_rb = Radiobutton(
            top, text="Tẩy", variable=self.ve_tool_var,
            value="eraser", command=on_tool_change
        )
        eraser_rb.grid(row=2, column=2, padx=5, pady=5, sticky="w")

        self.ve_cong_cu = self.ve_tool_var.get()
        on_tool_change()

    # ------------------------------------------------------------------
    # VẼ
    # ------------------------------------------------------------------
    def kich_hoat_ve(self):
        if not hasattr(self.master, "dang_ve"):
            self.master.dang_ve = False
        if not hasattr(self.master, "dang_cat"):
            self.master.dang_cat = False
        if not hasattr(self.master, "dang_dan"):
            self.master.dang_dan = False

        # tắt mode text
        self._disable_text_mode()

        self.master.dang_ve = not self.master.dang_ve

        if self.master.dang_ve:
            self.master.dang_cat = False
            self.master.dang_dan = False
            self.canvas.config(cursor="pencil")
            self.canvas.bind("<ButtonPress-1>", self.bat_dau_ve)
            self.canvas.bind("<B1-Motion>", self.ve_tiep)
            self.canvas.bind("<ButtonRelease-1>", self.ket_thuc_ve)
            self.mo_hop_thoai_ve()
        else:
            self.canvas.config(cursor="")
            self.canvas.unbind("<ButtonPress-1>")
            self.canvas.unbind("<B1-Motion>")
            self.canvas.unbind("<ButtonRelease-1>")

    def bat_dau_ve(self, event):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return
        self.luu_lich_su()
        self.bo_nho_tien.clear()
        self.x, self.y = event.x, event.y

        if self.ve_cong_cu == "eraser":
            self.img_before_stroke = self.master.anh_dang_xu_ly.copy()
        else:
            self.img_before_stroke = None

    def ve_tiep(self, event):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return

        x1, y1 = self.x, self.y
        x2, y2 = event.x, event.y

        if self.ti_le == 0:
            self.ti_le = 1

        ix1 = int((x1 - self.offset_x) * self.ti_le)
        iy1 = int((y1 - self.offset_y) * self.ti_le)
        ix2 = int((x2 - self.offset_x) * self.ti_le)
        iy2 = int((y2 - self.offset_y) * self.ti_le)

        width = max(1, int(self.ve_do_day))
        img = self.master.anh_dang_xu_ly

        if self.ve_cong_cu == "eraser" and self.img_before_stroke is not None:
            h, w = img.shape[:2]
            mask = np.zeros((h, w), dtype=np.uint8)
            cv2.line(mask, (ix1, iy1), (ix2, iy2),
                     255, thickness=width * 2, lineType=cv2.LINE_AA)

            coords = mask > 0
            img[coords] = self.img_before_stroke[coords]
            self.master.anh_dang_xu_ly = img
        else:
            r, g, b = self.ve_mau
            cv_color = (r, g, b)
            cv2.line(img, (ix1, iy1), (ix2, iy2),
                     cv_color, width, lineType=cv2.LINE_AA)
            self.master.anh_dang_xu_ly = img

        self.x, self.y = x2, y2
        self._keep_offset = True
        self.hien_thi_anh()

    def ket_thuc_ve(self, event):
        self._keep_offset = True
        self.hien_thi_anh()

    # ------------------------------------------------------------------
    # CẮT
    # ------------------------------------------------------------------
    def kich_hoat_cat(self):
        if not hasattr(self.master, "dang_cat"):
            self.master.dang_cat = False
        if not hasattr(self.master, "dang_ve"):
            self.master.dang_ve = False
        if not hasattr(self.master, "dang_dan"):
            self.master.dang_dan = False

        # tắt mode text
        self._disable_text_mode()

        self.master.dang_cat = True
        self.master.dang_ve = False
        self.master.dang_dan = False
        self.canvas.config(cursor="crosshair")
        self.canvas.bind("<ButtonPress-1>", self.bat_dau_cat)
        self.canvas.bind("<B1-Motion>", self.ve_vung_cat)
        self.canvas.bind("<ButtonRelease-1>", self.ket_thuc_cat)

    def bat_dau_cat(self, event):
        self.luu_lich_su()
        self.bo_nho_tien.clear()
        self.cat_bat_dau_x, self.cat_bat_dau_y = event.x, event.y
        self.cat_ket_thuc_x, self.cat_ket_thuc_y = event.x, event.y
        if self.hinh_chu_nhat_cat:
            self.canvas.delete(self.hinh_chu_nhat_cat)
            self.hinh_chu_nhat_cat = None

    def ve_vung_cat(self, event):
        self.cat_ket_thuc_x, self.cat_ket_thuc_y = event.x, event.y
        if self.hinh_chu_nhat_cat:
            self.canvas.delete(self.hinh_chu_nhat_cat)
        self.hinh_chu_nhat_cat = self.canvas.create_rectangle(
            self.cat_bat_dau_x, self.cat_bat_dau_y,
            self.cat_ket_thuc_x, self.cat_ket_thuc_y,
            outline="red"
        )

    def ket_thuc_cat(self, event):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return
        x1 = min(self.cat_bat_dau_x, self.cat_ket_thuc_x)
        y1 = min(self.cat_bat_dau_y, self.cat_ket_thuc_y)
        x2 = max(self.cat_bat_dau_x, self.cat_ket_thuc_x)
        y2 = max(self.cat_bat_dau_y, self.cat_ket_thuc_y)

        if self.ti_le == 0:
            self.ti_le = 1

        ix1 = int((x1 - self.offset_x) * self.ti_le)
        iy1 = int((y1 - self.offset_y) * self.ti_le)
        ix2 = int((x2 - self.offset_x) * self.ti_le)
        iy2 = int((y2 - self.offset_y) * self.ti_le)

        h, w = self.master.anh_dang_xu_ly.shape[:2]
        ix1 = max(0, min(ix1, w - 1))
        ix2 = max(0, min(ix2, w))
        iy1 = max(0, min(iy1, h - 1))
        iy2 = max(0, min(iy2, h))

        if ix2 > ix1 and iy2 > iy1:
            self.master.anh_dang_xu_ly = self.master.anh_dang_xu_ly[iy1:iy2, ix1:ix2]
            self._keep_offset = True
            self.hien_thi_anh()

        self.canvas.config(cursor="")
        self.canvas.unbind("<ButtonPress-1>")
        self.canvas.unbind("<B1-Motion>")
        self.canvas.unbind("<ButtonRelease-1>")

    # ------------------------------------------------------------------
    # XOAY
    # ------------------------------------------------------------------
    def xoay(self, goc):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return
        h, w = self.master.anh_dang_xu_ly.shape[:2]
        center = (w / 2, h / 2)
        M = cv2.getRotationMatrix2D(center, goc, 1.0)
        rotated = cv2.warpAffine(
            self.master.anh_dang_xu_ly, M, (w, h),
            flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
        )
        self.master.anh_dang_xoay = rotated
        self.master.anh_dang_xu_ly = rotated
        self.luu_lich_su()
        self.bo_nho_tien.clear()
        self._keep_offset = True
        self.hien_thi_anh()

    # ------------------------------------------------------------------
    # ĐỔI KÍCH THƯỚC ẢNH NỀN
    # ------------------------------------------------------------------
    def thay_doi_kich_thuoc(self, x, y):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return

        img = self.master.anh_dang_xu_ly
        h0, w0 = img.shape[:2]

        x = x.strip()
        y = y.strip()
        if x == "" and y == "":
            messagebox.showerror("Lỗi", "Vui lòng nhập ít nhất 1 chiều (X hoặc Y).")
            return

        try:
            if x != "" and y != "":
                new_w = int(x)
                new_h = int(y)
            elif x != "" and y == "":
                new_w = int(x)
                new_h = int(h0 * (new_w / w0))
            else:
                new_h = int(y)
                new_w = int(w0 * (new_h / h0))
        except ValueError:
            messagebox.showerror("Lỗi", "Kích thước phải là số nguyên.")
            return

        if new_w <= 0 or new_h <= 0:
            messagebox.showerror("Lỗi", "Kích thước phải > 0.")
            return

        self.luu_lich_su()
        self.bo_nho_tien.clear()
        self.master.anh_dang_xu_ly = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
        self._keep_offset = True
        self.hien_thi_anh()

    # ------------------------------------------------------------------
    # DÁN ẢNH
    # ------------------------------------------------------------------
    def kich_hoat_dan(self):
        if getattr(self.master, "anh_them", None) is None:
            return

        if not hasattr(self.master, "dang_dan"):
            self.master.dang_dan = False
        if not hasattr(self.master, "dang_ve"):
            self.master.dang_ve = False
        if not hasattr(self.master, "dang_cat"):
            self.master.dang_cat = False

        self._disable_text_mode()

        self.master.dang_dan = True
        self.master.dang_ve = False
        self.master.dang_cat = False
        self.sticker_scale = 1.0

        self.canvas.config(cursor="hand2")
        self.canvas.bind("<ButtonPress-1>", self.bat_dau_dan)

        self._keep_offset = True
        self.hien_thi_anh()

    def ve_preview_anh_them(self):
        sticker = getattr(self.master, "anh_them", None)
        if sticker is None:
            return

        self.canvas.delete("sticker_preview")
        self.canvas.delete("sticker_close")
        self.canvas.delete("sticker_size")
        self.canvas.delete("sticker_frame")

        h0, w0 = sticker.shape[:2]

        box = self.STICKER_PREVIEW_SIZE
        img_pil = Image.fromarray(sticker)
        img_pil.thumbnail((box, box), Image.LANCZOS)
        disp_w, disp_h = img_pil.size

        self.sticker_preview_photo = ImageTk.PhotoImage(img_pil)

        x0, y0 = 10, 10

        pad = 4
        x1_f = x0 - pad
        y1_f = y0 - pad
        x2_f = x0 + disp_w + pad
        y2_f = y0 + disp_h + pad

        self.canvas.create_rectangle(
            x1_f, y1_f, x2_f, y2_f,
            fill="#020617",
            outline="#f97316",
            width=2,
            tags=("sticker_frame",)
        )

        self.canvas.create_image(
            x0, y0,
            image=self.sticker_preview_photo,
            anchor="nw",
            tags=("sticker_preview",)
        )

        btn_w = 14
        btn_h = 12
        margin = 2

        x2_x = x0 + disp_w - margin
        x1_x = x2_x - btn_w
        y1_x = y0
        y2_x = y0 + btn_h

        self.canvas.create_rectangle(
            x1_x, y1_x, x2_x, y2_x,
            fill="red", outline="white", width=1,
            tags=("sticker_close",)
        )
        self.canvas.create_text(
            (x1_x + x2_x) // 2,
            (y1_x + y2_x) // 2,
            text="X",
            fill="white",
            font=("Arial", 8, "bold"),
            tags=("sticker_close",)
        )

        btn_w2 = 40
        btn_h2 = 14
        x1_s = x0
        y2_s = y0 + disp_h - margin
        y1_s = y2_s - btn_h2
        x2_s = x1_s + btn_w2

        self.canvas.create_rectangle(
            x1_s, y1_s, x2_s, y2_s,
            fill="#4b5563", outline="white", width=1,
            tags=("sticker_size",)
        )
        self.canvas.create_text(
            (x1_s + x2_s) // 2,
            (y1_s + y2_s) // 2,
            text="Size",
            fill="white",
            font=("Arial", 8, "bold"),
            tags=("sticker_size",)
        )

        self.canvas.tag_bind("sticker_close", "<Button-1>", self.tat_preview_anh_them)
        self.canvas.tag_bind("sticker_size", "<Button-1>", self.mo_hop_thoai_size_sticker)

    def tat_preview_anh_them(self, event=None):
        self.canvas.delete("sticker_preview")
        self.canvas.delete("sticker_close")
        self.canvas.delete("sticker_size")
        self.canvas.delete("sticker_frame")
        self.sticker_preview_photo = None

        if hasattr(self.master, "dang_dan"):
            self.master.dang_dan = False

        self.canvas.config(cursor="")
        self.canvas.unbind("<ButtonPress-1>")
        return "break"

    def bat_dau_dan(self, event):
        current_tags = self.canvas.gettags("current")
        if any(tag in current_tags for tag in ("sticker_preview", "sticker_close", "sticker_size", "sticker_frame")):
            return

        if (getattr(self.master, "anh_them", None) is None or
                getattr(self.master, "anh_dang_xu_ly", None) is None):
            return
        self.luu_lich_su()
        self.bo_nho_tien.clear()

        if self.ti_le == 0:
            self.ti_le = 1
        center_x = int((event.x - self.offset_x) * self.ti_le)
        center_y = int((event.y - self.offset_y) * self.ti_le)

        base = self.master.anh_dang_xu_ly
        sticker = self.master.anh_them

        h0, w0 = sticker.shape[:2]
        new_w = max(1, int(w0 * self.sticker_scale))
        new_h = max(1, int(h0 * self.sticker_scale))
        sticker_resized = cv2.resize(sticker, (new_w, new_h), interpolation=cv2.INTER_AREA)

        h_s, w_s = sticker_resized.shape[:2]
        h_b, w_b = base.shape[:2]

        x1 = center_x - w_s // 2
        y1 = center_y - h_s // 2
        x2 = x1 + w_s
        y2 = y1 + h_s

        bx1 = max(0, x1)
        by1 = max(0, y1)
        bx2 = min(w_b, x2)
        by2 = min(h_b, y2)
        if bx1 >= bx2 or by1 >= by2:
            return

        sx1 = bx1 - x1
        sy1 = by1 - y1
        sx2 = sx1 + (bx2 - bx1)
        sy2 = sy1 + (by2 - by1)

        sticker_roi = sticker_resized[sy1:sy2, sx1:sx2]
        b, g, r, a = cv2.split(sticker_roi)
        overlay_color = cv2.merge((b, g, r))
        mask = cv2.merge((a, a, a)) / 255.0

        roi = base[by1:by2, bx1:bx2]
        blended = roi * (1 - mask) + overlay_color * mask
        base[by1:by2, bx1:bx2] = blended.astype(np.uint8)

        self.master.anh_dang_xu_ly = base
        self._keep_offset = True
        self.hien_thi_anh()

    def mo_hop_thoai_size_sticker(self, event=None):
        if getattr(self.master, "anh_them", None) is None:
            messagebox.showwarning("Chưa có ảnh dán", "Vui lòng chọn 'Thêm ảnh dán' trước.")
            return "break"

        h0, w0 = self.master.anh_them.shape[:2]
        cur_width = int(w0 * self.sticker_scale)
        cur_height = int(h0 * self.sticker_scale)

        top = Toplevel(self)
        top.title("Kích thước ảnh dán")
        top.resizable(False, False)
        top.attributes("-topmost", True)

        Label(top, text="Chiều rộng (px):").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        entry_w = Entry(top, width=10)
        entry_w.grid(row=0, column=1, padx=5, pady=5)
        entry_w.insert(0, str(cur_width))

        Label(top, text="Chiều cao (px):").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        entry_h = Entry(top, width=10)
        entry_h.grid(row=1, column=1, padx=5, pady=5)
        entry_h.insert(0, str(cur_height))

        Label(top, text=f"Gốc: {w0} x {h0}").grid(row=2, column=0, columnspan=2,
                                                  padx=5, pady=2, sticky="w")

        Label(top, text="(Có thể bỏ trống 1 chiều,\nảnh sẽ giữ tỉ lệ)").grid(
            row=3, column=0, columnspan=2, padx=5, pady=2, sticky="w"
        )

        def apply_size():
            w_str = entry_w.get().strip()
            h_str = entry_h.get().strip()

            if not w_str and not h_str:
                messagebox.showerror("Lỗi", "Vui lòng nhập ít nhất 1 chiều.")
                return

            try:
                if w_str:
                    w_new = int(w_str)
                    if w_new <= 0:
                        raise ValueError
                else:
                    w_new = None

                if h_str:
                    h_new = int(h_str)
                    if h_new <= 0:
                        raise ValueError
                else:
                    h_new = None
            except ValueError:
                messagebox.showerror("Lỗi", "Kích thước phải là số nguyên > 0.")
                return

            if w_new is not None and h_new is not None:
                sx = w_new / float(w0)
                sy = h_new / float(h0)
                scale = min(sx, sy)
            elif w_new is not None:
                scale = w_new / float(w0)
            else:
                scale = h_new / float(h0)

            self.sticker_scale = max(0.1, min(5.0, scale))
            self._keep_offset = True
            self.hien_thi_anh()
            top.destroy()

        Button(top, text="Áp dụng", command=apply_size).grid(row=4, column=0, columnspan=2, pady=8)

        return "break"

    # ------------------------------------------------------------------
    # LẬT / TƯƠNG PHẢN
    # ------------------------------------------------------------------
    def lat_anh(self):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return
        self.luu_lich_su()
        self.bo_nho_tien.clear()
        self.master.anh_dang_xu_ly = cv2.flip(self.master.anh_dang_xu_ly, 1)
        self._keep_offset = True
        self.hien_thi_anh()

    def tang_tuong_phan(self, factor=1.3):
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return
        self.luu_lich_su()
        self.bo_nho_tien.clear()
        img_pil = Image.fromarray(self.master.anh_dang_xu_ly)
        enhancer = ImageEnhance.Contrast(img_pil)
        img_enhanced = enhancer.enhance(factor)
        self.master.anh_dang_xu_ly = np.array(img_enhanced)
        self._keep_offset = True
        self.hien_thi_anh()

    # ------------------------------------------------------------------
    # UNDO / REDO
    # ------------------------------------------------------------------
    def hoi_quay_anh(self):
        if hasattr(self.master, "bo_nho_anh") and self.master.bo_nho_anh:
            self.bo_nho_tien.append(self.master.anh_dang_xu_ly.copy())
            self.master.anh_dang_xu_ly = self.master.bo_nho_anh.pop()
            self._keep_offset = True
            self.hien_thi_anh()

    def tien_anh(self):
        if self.bo_nho_tien:
            self.master.bo_nho_anh.append(self.master.anh_dang_xu_ly.copy())
            self.master.anh_dang_xu_ly = self.bo_nho_tien.pop()
            self._keep_offset = True
            self.hien_thi_anh()

    # ------------------------------------------------------------------
    # TEXT TOOL: COMBOBOX FONT + FOLLOW CHUỘT
    # ------------------------------------------------------------------
    def mo_hop_thoai_text(self):
        if self.text_tool_window is not None and self.text_tool_window.winfo_exists():
            self.text_tool_window.lift()
            self.text_tool_window.attributes("-topmost", True)
            self.text_tool_window.after(10, lambda: self.text_tool_window.attributes("-topmost", True))
            return

        top = Toplevel(self)
        top.title("Công cụ chữ")
        top.resizable(False, False)
        top.attributes("-topmost", True)
        self.text_tool_window = top

        def on_close():
            self._disable_text_mode()
            if self.text_tool_window is not None:
                self.text_tool_window.destroy()
                self.text_tool_window = None

        top.protocol("WM_DELETE_WINDOW", on_close)

        # Nội dung
        Label(top, text="Nội dung:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        entry_text = Entry(top, width=26)
        entry_text.grid(row=0, column=1, columnspan=4, padx=5, pady=5, sticky="w")
        if self.text_content:
            entry_text.insert(0, self.text_content)

        # Màu chữ
        Label(top, text="Màu chữ:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        palette_frame = Frame(top)
        palette_frame.grid(row=1, column=1, columnspan=3, padx=5, pady=5, sticky="w")

        colors = ["#ffffff", "#000000", "#ff0000", "#00ff00",
                  "#0000ff", "#ffff00", "#00ffff", "#ff00ff"]

        def set_text_color_from_hex(hex_color):
            self.text_color = self._hex_to_rgb(hex_color)

        for c in colors:
            def make_cmd(col=c):
                return lambda: set_text_color_from_hex(col)
            btn = Button(palette_frame, bg=c, width=2, command=make_cmd(), relief="flat")
            btn.pack(side="left", padx=1)

        def chon_mau_text_tu_do():
            color = colorchooser.askcolor(initialcolor="#ffffff")[0]
            if color:
                r, g, b = map(int, color)
                self.text_color = (r, g, b)

        Button(top, text="Chọn màu...", command=chon_mau_text_tu_do).grid(
            row=1, column=4, padx=5, pady=5, sticky="w"
        )

        # Font + Combobox
        Label(top, text="Font:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        font_frame = Frame(top)
        font_frame.grid(row=2, column=1, columnspan=4, padx=5, pady=5, sticky="w")

        font_items = [
            ("Arial", "arial"),
            ("Times New Roman", "times"),
            ("Consolas", "consolas"),
            ("Tahoma", "tahoma"),
            ("Verdana", "verdana"),
            ("Courier New", "courier"),
            ("Comic Sans MS", "comic"),
        ]
        font_names = [name for name, _ in font_items]

        if not self.text_font_var.get() or self.text_font_var.get() not in font_names:
            self.text_font_var.set(font_names[0])

        self.font_combobox = ttk.Combobox(
            font_frame,
            values=font_names,
            textvariable=self.text_font_var,
            state="readonly",
            width=20
        )
        self.font_combobox.pack(fill="x", padx=2, pady=2)

        # Size
        Label(top, text="Size:").grid(row=3, column=0, padx=5, pady=5, sticky="w")
        size_scale = Scale(
            top, from_=8, to=120, orient=HORIZONTAL,
            length=220
        )
        size_scale.set(self.text_font_size)
        size_scale.grid(row=3, column=1, columnspan=4, padx=5, pady=5, sticky="w")

        # Góc xoay
        Label(top, text="Góc xoay:").grid(row=4, column=0, padx=5, pady=5, sticky="w")
        angle_scale = Scale(
            top, from_=-180, to=180, orient=HORIZONTAL,
            length=220
        )
        angle_scale.set(int(self.text_angle))
        angle_scale.grid(row=4, column=1, columnspan=4, padx=5, pady=5, sticky="w")

        def apply_text_settings():
            txt = entry_text.get().strip()
            if not txt:
                messagebox.showerror("Lỗi", "Vui lòng nhập nội dung chữ.")
                return

            self.text_content = txt
            self.text_font_size = int(size_scale.get())
            self.text_angle = float(angle_scale.get())

            selected_name = self.text_font_var.get()
            name_to_key = {name: key for (name, key) in font_items}
            key = name_to_key.get(selected_name, "arial")

            font_paths = {
                "arial":    r"C:\Windows\Fonts\arial.ttf",
                "times":    r"C:\Windows\Fonts\times.ttf",       # Times New Roman
                "consolas": r"C:\Windows\Fonts\consola.ttf",
                "tahoma":   r"C:\Windows\Fonts\tahoma.ttf",
                "verdana":  r"C:\Windows\Fonts\verdana.ttf",
                "courier":  r"C:\Windows\Fonts\cour.ttf",        # tuỳ máy
                "comic":    r"C:\Windows\Fonts\comic.ttf",       # tuỳ máy
            }
            self.text_font_path = font_paths.get(key, None)

            self._create_text_image()
            if self.text_pil_img is not None:
                self._enable_text_mode()
                # Không hiện thông báo nữa
            else:
                messagebox.showerror("Lỗi", "Không tạo được ảnh chữ.")


        Button(top, text="Áp dụng / Bật đặt chữ",
               command=apply_text_settings, bg="#16a34a", fg="white").grid(
            row=5, column=0, columnspan=3, padx=5, pady=10
        )

        Button(top, text="Đóng", command=on_close,
               bg="#ef4444", fg="white").grid(
            row=5, column=3, columnspan=2, padx=5, pady=10
        )

    def _create_text_image(self):
        """Tạo ảnh chữ RGBA (PIL + numpy) dựa trên text hiện tại."""
        if not self.text_content:
            self.text_pil_img = None
            self.text_rgba = None
            return

        try:
            if self.text_font_path is not None:
                font = ImageFont.truetype(self.text_font_path, self.text_font_size)
            else:
                font = ImageFont.truetype("arial.ttf", self.text_font_size)
        except Exception:
            font = ImageFont.load_default()

        # Dùng textbbox nhưng PHẢI bù lại offset (left, top)
        dummy_img = Image.new("RGBA", (1, 1), (0, 0, 0, 0))
        draw_dummy = ImageDraw.Draw(dummy_img)

        left, top, right, bottom = draw_dummy.textbbox((0, 0), self.text_content, font=font)
        text_w = right - left
        text_h = bottom - top

        # Tạo ảnh đủ bao hết bbox
        text_img = Image.new("RGBA", (text_w + 4, text_h + 4), (0, 0, 0, 0))
        draw = ImageDraw.Draw(text_img)

        r, g, b = self.text_color

        # Vẽ chữ tại (2 - left, 2 - top) để không bị cắt
        origin_x = 2 - left
        origin_y = 2 - top
        draw.text((origin_x, origin_y), self.text_content, font=font, fill=(r, g, b, 255))

        # Xoay chữ nếu có
        if abs(self.text_angle) > 0.1:
            text_img = text_img.rotate(-self.text_angle, expand=True, resample=Image.BICUBIC)

        self.text_pil_img = text_img
        self.text_rgba = np.array(text_img)


    def _enable_text_mode(self):
        if self.text_pil_img is None or self.text_rgba is None:
            return

        if hasattr(self.master, "dang_ve"):
            self.master.dang_ve = False
        if hasattr(self.master, "dang_cat"):
            self.master.dang_cat = False
        if hasattr(self.master, "dang_dan"):
            self.master.dang_dan = False

        self.canvas.unbind("<ButtonPress-1>")
        self.canvas.unbind("<B1-Motion>")
        self.canvas.unbind("<ButtonRelease-1>")

        self.text_mode_active = True
        self.canvas.config(cursor="tcross")

        self.canvas.bind("<Motion>", self._on_text_move)
        self.canvas.bind("<Button-1>", self._on_text_click)

    def _disable_text_mode(self):
        self.text_mode_active = False
        self.canvas.delete("text_preview")
        self.text_preview_photo = None
        self.canvas.unbind("<Motion>")
        self.canvas.unbind("<Button-1>")
        self.canvas.config(cursor="")

    def _on_text_move(self, event):
        if not self.text_mode_active or self.text_pil_img is None:
            return

        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return

        if self.ti_le == 0:
            self.ti_le = 1

        self.canvas.delete("text_preview")

        ix = int((event.x - self.offset_x) * self.ti_le)
        iy = int((event.y - self.offset_y) * self.ti_le)
        self.text_current_ix = ix
        self.text_current_iy = iy

        scale = 1.0 / self.ti_le
        disp_w = max(1, int(self.text_pil_img.width * scale))
        disp_h = max(1, int(self.text_pil_img.height * scale))

        preview_pil = self.text_pil_img.resize((disp_w, disp_h), Image.LANCZOS)
        self.text_preview_photo = ImageTk.PhotoImage(preview_pil)

        self.canvas.create_image(
            event.x, event.y,
            image=self.text_preview_photo,
            anchor="center",
            tags="text_preview"
        )

    def _on_text_click(self, event):
        if not self.text_mode_active or self.text_rgba is None:
            return
        if getattr(self.master, "anh_dang_xu_ly", None) is None:
            return

        if self.ti_le == 0:
            self.ti_le = 1

        ix = int((event.x - self.offset_x) * self.ti_le)
        iy = int((event.y - self.offset_y) * self.ti_le)
        self.text_current_ix = ix
        self.text_current_iy = iy

        self.luu_lich_su()
        self.bo_nho_tien.clear()

        self._apply_text_to_image(ix, iy)
        self._keep_offset = True
        self.hien_thi_anh()

    def _apply_text_to_image(self, center_x, center_y):
        base = getattr(self.master, "anh_dang_xu_ly", None)
        if base is None or self.text_rgba is None:
            return

        h_s, w_s = self.text_rgba.shape[:2]
        h_b, w_b = base.shape[:2]

        x1 = center_x - w_s // 2
        y1 = center_y - h_s // 2
        x2 = x1 + w_s
        y2 = y1 + h_s

        bx1 = max(0, x1)
        by1 = max(0, y1)
        bx2 = min(w_b, x2)
        by2 = min(h_b, y2)
        if bx1 >= bx2 or by1 >= by2:
            return

        sx1 = bx1 - x1
        sy1 = by1 - y1
        sx2 = sx1 + (bx2 - bx1)
        sy2 = sy1 + (by2 - by1)

        sticker_roi = self.text_rgba[sy1:sy2, sx1:sx2]
        b, g, r, a = cv2.split(sticker_roi)
        overlay_color = cv2.merge((b, g, r))
        mask = cv2.merge((a, a, a)) / 255.0

        roi = base[by1:by2, bx1:bx2]
        blended = roi * (1 - mask) + overlay_color * mask
        base[by1:by2, bx1:bx2] = blended.astype(np.uint8)

        self.master.anh_dang_xu_ly = base
