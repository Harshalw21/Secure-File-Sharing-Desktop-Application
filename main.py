"""Modern Blue & White Tkinter GUI for the Secure File Sharing Desktop Application."""

import os
import queue
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from database import Database
from encryption import decrypt_file, encrypt_file


BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Professional Blue & White Theme
BG_APP = "#f1f5f9"
BG_WELCOME = "#eff6ff"
WHITE = "#ffffff"
SIDEBAR_BG = "#1e3a8a"
SIDEBAR_BTN = "#1e40af"
SIDEBAR_ACTIVE = "#2563eb"
SIDEBAR_EXIT = "#dc2626"
PRIMARY_BLUE = "#2563eb"
PRIMARY_DARK = "#1d4ed8"
ACCENT_LIGHT = "#dbeafe"
BORDER_COLOR = "#cbd5e1"
TEXT_DARK = "#0f172a"
TEXT_MUTED = "#475569"
SUCCESS_GREEN = "#15803d"
SUCCESS_BG = "#dcfce7"
ERROR_RED = "#b91c1c"
ERROR_BG = "#fee2e2"


def suggest_decrypted_name(encrypted_path):
    """Build a safe default output filename without overwriting the original."""
    base = os.path.basename(encrypted_path)
    if base.lower().endswith(".encrypted") and len(base) > len(".encrypted"):
        base = base[: -len(".encrypted")]
    return f"decrypted_{base}"


def draw_shield_logo(canvas, size=48, bg_color=SIDEBAR_BG):
    """Draw a crisp shield-and-lock vector emblem on a Tkinter Canvas."""
    canvas.configure(bg=bg_color, highlightthickness=0, width=size, height=size)
    s = size
    # Shield polygon
    canvas.create_polygon(
        s * 0.50, s * 0.06,
        s * 0.88, s * 0.22,
        s * 0.82, s * 0.68,
        s * 0.50, s * 0.94,
        s * 0.18, s * 0.68,
        s * 0.12, s * 0.22,
        fill="#3b82f6",
        outline="#93c5fd",
        width=2,
        smooth=False,
    )
    # Lock shackle
    canvas.create_arc(
        s * 0.36, s * 0.28, s * 0.64, s * 0.54,
        start=0, extent=180, style="arc", outline=WHITE, width=max(2, int(s * 0.06))
    )
    # Lock body
    canvas.create_rectangle(
        s * 0.32, s * 0.44, s * 0.68, s * 0.72,
        fill=WHITE, outline=WHITE
    )


class SecureFileSharingApp:
    """Main Tkinter desktop application with Welcome screen and Dashboard."""

    def __init__(self, root, db_path=None, encrypted_dir=None):
        self.root = root
        self.root.title("Secure File Sharing")
        self.root.geometry("940x600")
        self.root.minsize(820, 540)
        self.root.configure(bg=BG_APP)

        self.encrypted_dir = encrypted_dir or os.path.join(BASE_DIR, "encrypted_files")
        os.makedirs(self.encrypted_dir, exist_ok=True)

        self.db = Database(db_path or os.path.join(BASE_DIR, "secure_files.db"))
        self.current_user = ""
        self.is_busy = False
        self.active_page = "encrypt"

        self.selected_encrypt_file = ""
        self.selected_decrypt_file = ""

        self.main_container = tk.Frame(self.root, bg=BG_APP)
        self.main_container.pack(fill="both", expand=True)

        self._configure_styles()
        self.show_welcome_screen()

    def _configure_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure(
            "Treeview",
            rowheight=30,
            font=("Segoe UI", 10),
            background=WHITE,
            fieldbackground=WHITE,
            foreground=TEXT_DARK,
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 10, "bold"),
            background=ACCENT_LIGHT,
            foreground="#1e3a8a",
            relief="flat",
        )
        style.map("Treeview", background=[("selected", "#bfdbfe")], foreground=[("selected", TEXT_DARK)])
        style.configure(
            "Blue.Horizontal.TProgressbar",
            troughcolor="#e2e8f0",
            background=PRIMARY_BLUE,
            thickness=10,
        )

    def _clear_container(self):
        for widget in self.main_container.winfo_children():
            widget.destroy()

    # ------------------------------------------------------------------
    # Welcome Screen (Any Username & Any Password, No DB Authentication)
    # ------------------------------------------------------------------

    def show_welcome_screen(self):
        """Render the modern Welcome screen without login/register tabs."""
        self._clear_container()

        backdrop = tk.Frame(self.main_container, bg=BG_WELCOME)
        backdrop.pack(fill="both", expand=True)

        card = tk.Frame(
            backdrop,
            bg=WHITE,
            highlightbackground="#bfdbfe",
            highlightthickness=2,
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=460)

        # Top Blue Banner inside Card
        banner = tk.Frame(card, bg=PRIMARY_DARK, padx=24, pady=22)
        banner.pack(fill="x")

        logo_canvas = tk.Canvas(banner)
        draw_shield_logo(logo_canvas, size=52, bg_color=PRIMARY_DARK)
        logo_canvas.pack(pady=(0, 8))

        tk.Label(
            banner,
            text="Secure File Sharing",
            font=("Segoe UI", 20, "bold"),
            bg=PRIMARY_DARK,
            fg=WHITE,
        ).pack()

        tk.Label(
            banner,
            text="Protect your files with password-based encryption.",
            font=("Segoe UI", 10),
            bg=PRIMARY_DARK,
            fg="#dbeafe",
        ).pack(pady=(4, 0))

        # Form Body
        form = tk.Frame(card, bg=WHITE, padx=30, pady=24)
        form.pack(fill="both", expand=True)

        tk.Label(
            form,
            text="Username",
            bg=WHITE,
            fg=TEXT_DARK,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        self.welcome_user_entry = tk.Entry(
            form,
            font=("Segoe UI", 11),
            bg="#f8fafc",
            fg=TEXT_DARK,
            relief="solid",
            bd=1,
        )
        self.welcome_user_entry.pack(fill="x", pady=(4, 14), ipady=6)
        self.welcome_user_entry.focus_set()

        tk.Label(
            form,
            text="Password",
            bg=WHITE,
            fg=TEXT_DARK,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        self.welcome_pass_entry = tk.Entry(
            form,
            font=("Segoe UI", 11),
            show="*",
            bg="#f8fafc",
            fg=TEXT_DARK,
            relief="solid",
            bd=1,
        )
        self.welcome_pass_entry.pack(fill="x", pady=(4, 8), ipady=6)
        self.welcome_pass_entry.bind("<Return>", lambda _e: self.handle_continue())

        self.show_welcome_pw_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            form,
            text="Show / Hide Password",
            variable=self.show_welcome_pw_var,
            command=lambda: self.welcome_pass_entry.config(
                show="" if self.show_welcome_pw_var.get() else "*"
            ),
            bg=WHITE,
            fg=TEXT_MUTED,
            activebackground=WHITE,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 18))

        tk.Button(
            form,
            text="Continue  →",
            command=self.handle_continue,
            bg=PRIMARY_BLUE,
            activebackground=PRIMARY_DARK,
            fg=WHITE,
            activeforeground=WHITE,
            font=("Segoe UI", 12, "bold"),
            relief="flat",
            cursor="hand2",
            pady=10,
        ).pack(fill="x")

        tk.Label(
            form,
            text="Enter any username and password to open the dashboard.\nYour password is never saved.",
            font=("Segoe UI", 9),
            bg=WHITE,
            fg=TEXT_MUTED,
            justify="center",
        ).pack(pady=(12, 0))

    def handle_continue(self):
        """Accept any username and password (never saved or validated against DB)."""
        username = self.welcome_user_entry.get().strip()
        if not username:
            messagebox.showwarning("Username Required", "Please enter a username to continue.")
            return False

        # Never store the welcome password anywhere; clear it immediately
        self.current_user = username
        self.welcome_pass_entry.delete(0, tk.END)
        self.selected_encrypt_file = ""
        self.selected_decrypt_file = ""
        self.show_dashboard()
        return True

    # ------------------------------------------------------------------
    # Dashboard Layout & Sidebar Navigation
    # ------------------------------------------------------------------

    def show_dashboard(self):
        """Build the modern Blue & White dashboard layout."""
        self._clear_container()

        root_split = tk.Frame(self.main_container, bg=BG_APP)
        root_split.pack(fill="both", expand=True)

        # Left Blue Sidebar
        sidebar = tk.Frame(root_split, bg=SIDEBAR_BG, width=230)
        sidebar.pack(fill="y", side="left")
        sidebar.pack_propagate(False)

        brand_box = tk.Frame(sidebar, bg=SIDEBAR_BG, padx=16, pady=20)
        brand_box.pack(fill="x")

        logo = tk.Canvas(brand_box)
        draw_shield_logo(logo, size=44, bg_color=SIDEBAR_BG)
        logo.pack(side="left", padx=(0, 10))

        title_col = tk.Frame(brand_box, bg=SIDEBAR_BG)
        title_col.pack(side="left", fill="x")
        tk.Label(
            title_col,
            text="Secure File",
            font=("Segoe UI", 12, "bold"),
            bg=SIDEBAR_BG,
            fg=WHITE,
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Sharing",
            font=("Segoe UI", 12, "bold"),
            bg=SIDEBAR_BG,
            fg="#93c5fd",
            anchor="w",
        ).pack(anchor="w")

        tk.Frame(sidebar, bg="#3b82f6", height=1).pack(fill="x", padx=16, pady=(0, 14))

        # Navigation Buttons
        nav_frame = tk.Frame(sidebar, bg=SIDEBAR_BG, padx=14)
        nav_frame.pack(fill="both", expand=True)

        self.nav_buttons = {}
        nav_defs = [
            ("encrypt", "🔒  Encrypt File", self.show_encrypt_view),
            ("decrypt", "🔓  Decrypt File", self.show_decrypt_view),
            ("files", "📁  My Files", self.show_my_files_view),
            ("about", "ℹ️  About", self.show_about_view),
        ]

        for key, label, cmd in nav_defs:
            btn = tk.Button(
                nav_frame,
                text=label,
                command=cmd,
                bg=SIDEBAR_BTN,
                activebackground=SIDEBAR_ACTIVE,
                fg=WHITE,
                activeforeground=WHITE,
                font=("Segoe UI", 11, "bold"),
                relief="flat",
                anchor="w",
                padx=14,
                pady=10,
                cursor="hand2",
            )
            btn.pack(fill="x", pady=5)
            self.nav_buttons[key] = btn

        # Exit Button at bottom of sidebar
        exit_box = tk.Frame(sidebar, bg=SIDEBAR_BG, padx=14, pady=16)
        exit_box.pack(fill="x", side="bottom")
        tk.Button(
            exit_box,
            text="🚪  Exit",
            command=self.handle_exit,
            bg=SIDEBAR_EXIT,
            activebackground="#b91c1c",
            fg=WHITE,
            activeforeground=WHITE,
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            anchor="w",
            padx=14,
            pady=10,
            cursor="hand2",
        ).pack(fill="x")

        # Right Workspace
        right_area = tk.Frame(root_split, bg=BG_APP)
        right_area.pack(fill="both", expand=True, side="left")

        # Top Welcome Header
        top_bar = tk.Frame(
            right_area,
            bg=WHITE,
            height=62,
            padx=24,
            highlightbackground="#dbeafe",
            highlightthickness=1,
        )
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)

        self.welcome_banner_label = tk.Label(
            top_bar,
            text=f"Welcome, {self.current_user}!",
            font=("Segoe UI", 15, "bold"),
            bg=WHITE,
            fg=SIDEBAR_BG,
        )
        self.welcome_banner_label.pack(side="left", pady=14)

        tk.Label(
            top_bar,
            text="Fernet + PBKDF2-SHA256",
            font=("Segoe UI", 9, "bold"),
            bg=ACCENT_LIGHT,
            fg=PRIMARY_DARK,
            padx=10,
            pady=4,
        ).pack(side="right", pady=16)

        self.content_area = tk.Frame(right_area, bg=BG_APP, padx=24, pady=20)
        self.content_area.pack(fill="both", expand=True)

        self.show_encrypt_view()

    def _set_active_nav(self, active_key):
        self.active_page = active_key
        for key, btn in self.nav_buttons.items():
            btn.config(bg=SIDEBAR_ACTIVE if key == active_key else SIDEBAR_BTN)

    def _clear_content(self):
        for widget in self.content_area.winfo_children():
            widget.destroy()

    def _make_card(self):
        card = tk.Frame(
            self.content_area,
            bg=WHITE,
            highlightbackground="#bfdbfe",
            highlightthickness=1,
            padx=26,
            pady=22,
        )
        card.pack(fill="both", expand=True)
        return card

    # ------------------------------------------------------------------
    # Page 1: Encrypt File
    # ------------------------------------------------------------------

    def show_encrypt_view(self):
        """Show the password-based Encrypt File page."""
        self._set_active_nav("encrypt")
        self._clear_content()
        card = self._make_card()

        tk.Label(
            card,
            text="🔒  Encrypt File",
            font=("Segoe UI", 16, "bold"),
            bg=WHITE,
            fg=SIDEBAR_BG,
        ).pack(anchor="w")

        tk.Label(
            card,
            text="Select any file, enter a password, and save the encrypted copy safely.",
            font=("Segoe UI", 10),
            bg=WHITE,
            fg=TEXT_MUTED,
        ).pack(anchor="w", pady=(2, 18))

        # 1. Select File
        tk.Label(
            card, text="1. Select File", bg=WHITE, fg=TEXT_DARK, font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        file_row = tk.Frame(card, bg=WHITE)
        file_row.pack(fill="x", pady=(6, 4))

        name_text = (
            os.path.basename(self.selected_encrypt_file)
            if self.selected_encrypt_file
            else "No file selected"
        )
        self.encrypt_filename_label = tk.Label(
            file_row,
            text=name_text,
            bg="#f8fafc",
            fg=TEXT_DARK,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            padx=12,
            pady=9,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        self.encrypt_filename_label.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.encrypt_select_btn = tk.Button(
            file_row,
            text="📂  Select File",
            command=self.browse_encrypt_file,
            bg=SIDEBAR_BG,
            activebackground=PRIMARY_DARK,
            fg=WHITE,
            activeforeground=WHITE,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            padx=16,
            pady=8,
        )
        self.encrypt_select_btn.pack(side="right")

        self.encrypt_path_sub = tk.Label(
            card,
            text=self.selected_encrypt_file or "Path will appear here after selection",
            bg=WHITE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 8),
            anchor="w",
        )
        self.encrypt_path_sub.pack(fill="x", pady=(0, 14))

        # 2. Password Input
        tk.Label(
            card, text="2. Password", bg=WHITE, fg=TEXT_DARK, font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        self.encrypt_pass_entry = tk.Entry(
            card, font=("Segoe UI", 11), show="*", bg="#f8fafc", fg=TEXT_DARK, relief="solid", bd=1
        )
        self.encrypt_pass_entry.pack(fill="x", pady=(6, 6), ipady=6)

        self.show_encrypt_pw_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            card,
            text="Show / Hide Password",
            variable=self.show_encrypt_pw_var,
            command=lambda: self.encrypt_pass_entry.config(
                show="" if self.show_encrypt_pw_var.get() else "*"
            ),
            bg=WHITE,
            fg=TEXT_MUTED,
            activebackground=WHITE,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 16))

        # 3. Encrypt Button + Progress
        self.encrypt_action_btn = tk.Button(
            card,
            text="🔒  Encrypt File",
            command=self.handle_encrypt_file,
            bg=PRIMARY_BLUE,
            activebackground=PRIMARY_DARK,
            fg=WHITE,
            activeforeground=WHITE,
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            cursor="hand2",
            padx=24,
            pady=10,
        )
        self.encrypt_action_btn.pack(anchor="w")

        self.encrypt_progress = ttk.Progressbar(
            card, style="Blue.Horizontal.TProgressbar", mode="determinate", maximum=100
        )
        self.encrypt_progress.pack(fill="x", pady=(16, 6))

        self.encrypt_status_label = tk.Label(
            card,
            text="Ready to encrypt.",
            bg=WHITE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            padx=8,
            pady=6,
        )
        self.encrypt_status_label.pack(fill="x")

    def browse_encrypt_file(self):
        path = filedialog.askopenfilename(title="Select File to Encrypt")
        if path:
            self.selected_encrypt_file = path
            if hasattr(self, "encrypt_filename_label"):
                self.encrypt_filename_label.config(text=os.path.basename(path))
            if hasattr(self, "encrypt_path_sub"):
                self.encrypt_path_sub.config(text=path)

    def handle_encrypt_file(self, run_async=True):
        if self.is_busy:
            return False
        if not self.selected_encrypt_file:
            messagebox.showwarning("No File Selected", "Please select a file to encrypt.")
            return False

        password = self.encrypt_pass_entry.get()
        if not password:
            messagebox.showwarning("Password Required", "Please enter an encryption password.")
            return False

        default_name = f"{os.path.basename(self.selected_encrypt_file)}.encrypted"
        output_path = filedialog.asksaveasfilename(
            title="Save Encrypted File",
            initialdir=self.encrypted_dir,
            initialfile=default_name,
            defaultextension=".encrypted",
            filetypes=[("Encrypted Files", "*.encrypted"), ("All Files", "*.*")],
        )
        if not output_path:
            return False

        source_path = self.selected_encrypt_file

        if not run_async:
            try:
                self.encrypt_progress["value"] = 40
                saved_path = encrypt_file(source_path, output_path, password)
                self._on_encrypt_success(saved_path)
                return True
            except Exception as exc:
                self._on_encrypt_error(str(exc))
                return False

        self.is_busy = True
        self.encrypt_action_btn.config(state="disabled")
        self.encrypt_progress.config(mode="indeterminate")
        self.encrypt_progress.start(12)
        self.encrypt_status_label.config(
            text="Encrypting file with PBKDF2HMAC + Fernet...", bg=ACCENT_LIGHT, fg=PRIMARY_DARK
        )

        result_queue = queue.Queue()

        def _worker():
            try:
                saved_path = encrypt_file(source_path, output_path, password)
                result_queue.put((True, saved_path))
            except Exception as exc:
                result_queue.put((False, str(exc)))

        def _poll_result():
            try:
                ok, payload = result_queue.get_nowait()
            except queue.Empty:
                self.root.after(40, _poll_result)
                return
            self._finish_encrypt_async(ok, payload)

        self.root.after(40, _poll_result)
        threading.Thread(target=_worker, daemon=True).start()
        return True

    def _finish_encrypt_async(self, ok, payload):
        self.is_busy = False
        if hasattr(self, "encrypt_progress"):
            self.encrypt_progress.stop()
            self.encrypt_progress.config(mode="determinate")
        if hasattr(self, "encrypt_action_btn"):
            self.encrypt_action_btn.config(state="normal")
        if ok:
            self._on_encrypt_success(payload)
        else:
            self._on_encrypt_error(payload)

    def _on_encrypt_success(self, saved_path):
        self.db.add_file_record(
            self.current_user, os.path.basename(saved_path), "Encrypted", "Success"
        )
        if hasattr(self, "encrypt_progress"):
            self.encrypt_progress["value"] = 100
        if hasattr(self, "encrypt_pass_entry"):
            self.encrypt_pass_entry.delete(0, tk.END)
            self.show_encrypt_pw_var.set(False)
            self.encrypt_pass_entry.config(show="*")
        if hasattr(self, "encrypt_status_label"):
            self.encrypt_status_label.config(
                text=f"Encrypted successfully: {saved_path}",
                bg=SUCCESS_BG,
                fg=SUCCESS_GREEN,
            )
        messagebox.showinfo(
            "Encryption Successful",
            f"File encrypted successfully!\n\nSaved at:\n{saved_path}",
        )

    def _on_encrypt_error(self, error_msg):
        if hasattr(self, "encrypt_progress"):
            self.encrypt_progress["value"] = 0
        if hasattr(self, "encrypt_status_label"):
            self.encrypt_status_label.config(text=error_msg, bg=ERROR_BG, fg=ERROR_RED)
        messagebox.showerror("Encryption Error", error_msg)

    # ------------------------------------------------------------------
    # Page 2: Decrypt File
    # ------------------------------------------------------------------

    def show_decrypt_view(self):
        """Show the password-based Decrypt File page."""
        self._set_active_nav("decrypt")
        self._clear_content()
        card = self._make_card()

        tk.Label(
            card,
            text="🔓  Decrypt File",
            font=("Segoe UI", 16, "bold"),
            bg=WHITE,
            fg=SIDEBAR_BG,
        ).pack(anchor="w")

        tk.Label(
            card,
            text="Select an encrypted file and enter the password used during encryption.",
            font=("Segoe UI", 10),
            bg=WHITE,
            fg=TEXT_MUTED,
        ).pack(anchor="w", pady=(2, 18))

        # 1. Select Encrypted File
        tk.Label(
            card,
            text="1. Select Encrypted File",
            bg=WHITE,
            fg=TEXT_DARK,
            font=("Segoe UI", 10, "bold"),
        ).pack(anchor="w")

        file_row = tk.Frame(card, bg=WHITE)
        file_row.pack(fill="x", pady=(6, 4))

        name_text = (
            os.path.basename(self.selected_decrypt_file)
            if self.selected_decrypt_file
            else "No encrypted file selected"
        )
        self.decrypt_filename_label = tk.Label(
            file_row,
            text=name_text,
            bg="#f8fafc",
            fg=TEXT_DARK,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            padx=12,
            pady=9,
            highlightbackground=BORDER_COLOR,
            highlightthickness=1,
        )
        self.decrypt_filename_label.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.decrypt_select_btn = tk.Button(
            file_row,
            text="📂  Select Encrypted File",
            command=self.browse_decrypt_file,
            bg=SIDEBAR_BG,
            activebackground=PRIMARY_DARK,
            fg=WHITE,
            activeforeground=WHITE,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=8,
        )
        self.decrypt_select_btn.pack(side="right")

        self.decrypt_path_sub = tk.Label(
            card,
            text=self.selected_decrypt_file or "Path will appear here after selection",
            bg=WHITE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 8),
            anchor="w",
        )
        self.decrypt_path_sub.pack(fill="x", pady=(0, 14))

        # 2. Password Input
        tk.Label(
            card, text="2. Password", bg=WHITE, fg=TEXT_DARK, font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        self.decrypt_pass_entry = tk.Entry(
            card, font=("Segoe UI", 11), show="*", bg="#f8fafc", fg=TEXT_DARK, relief="solid", bd=1
        )
        self.decrypt_pass_entry.pack(fill="x", pady=(6, 6), ipady=6)

        self.show_decrypt_pw_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            card,
            text="Show / Hide Password",
            variable=self.show_decrypt_pw_var,
            command=lambda: self.decrypt_pass_entry.config(
                show="" if self.show_decrypt_pw_var.get() else "*"
            ),
            bg=WHITE,
            fg=TEXT_MUTED,
            activebackground=WHITE,
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(0, 16))

        # 3. Decrypt Button + Progress
        self.decrypt_action_btn = tk.Button(
            card,
            text="🔓  Decrypt File",
            command=self.handle_decrypt_file,
            bg=PRIMARY_BLUE,
            activebackground=PRIMARY_DARK,
            fg=WHITE,
            activeforeground=WHITE,
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            cursor="hand2",
            padx=24,
            pady=10,
        )
        self.decrypt_action_btn.pack(anchor="w")

        self.decrypt_progress = ttk.Progressbar(
            card, style="Blue.Horizontal.TProgressbar", mode="determinate", maximum=100
        )
        self.decrypt_progress.pack(fill="x", pady=(16, 6))

        self.decrypt_status_label = tk.Label(
            card,
            text="Ready to decrypt.",
            bg=WHITE,
            fg=TEXT_MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            padx=8,
            pady=6,
        )
        self.decrypt_status_label.pack(fill="x")

    def browse_decrypt_file(self):
        path = filedialog.askopenfilename(
            title="Select Encrypted File",
            initialdir=self.encrypted_dir,
            filetypes=[("Encrypted Files", "*.encrypted"), ("All Files", "*.*")],
        )
        if path:
            self.selected_decrypt_file = path
            if hasattr(self, "decrypt_filename_label"):
                self.decrypt_filename_label.config(text=os.path.basename(path))
            if hasattr(self, "decrypt_path_sub"):
                self.decrypt_path_sub.config(text=path)

    def handle_decrypt_file(self, run_async=True):
        if self.is_busy:
            return False
        if not self.selected_decrypt_file:
            messagebox.showwarning("No File Selected", "Please select an encrypted file.")
            return False

        password = self.decrypt_pass_entry.get()
        if not password:
            messagebox.showwarning("Password Required", "Please enter the decryption password.")
            return False

        output_path = filedialog.asksaveasfilename(
            title="Save Decrypted File",
            initialfile=suggest_decrypted_name(self.selected_decrypt_file),
            filetypes=[("All Files", "*.*")],
        )
        if not output_path:
            return False

        source_path = self.selected_decrypt_file

        if not run_async:
            try:
                self.decrypt_progress["value"] = 40
                saved_path = decrypt_file(source_path, output_path, password)
                self._on_decrypt_success(saved_path)
                return True
            except Exception as exc:
                self._on_decrypt_error(source_path, str(exc))
                return False

        self.is_busy = True
        self.decrypt_action_btn.config(state="disabled")
        self.decrypt_progress.config(mode="indeterminate")
        self.decrypt_progress.start(12)
        self.decrypt_status_label.config(
            text="Verifying password and decrypting file...", bg=ACCENT_LIGHT, fg=PRIMARY_DARK
        )

        result_queue = queue.Queue()

        def _worker():
            try:
                saved_path = decrypt_file(source_path, output_path, password)
                result_queue.put((True, saved_path))
            except Exception as exc:
                result_queue.put((False, str(exc)))

        def _poll_result():
            try:
                ok, payload = result_queue.get_nowait()
            except queue.Empty:
                self.root.after(40, _poll_result)
                return
            self._finish_decrypt_async(ok, source_path, payload)

        self.root.after(40, _poll_result)
        threading.Thread(target=_worker, daemon=True).start()
        return True

    def _finish_decrypt_async(self, ok, source_path, payload):
        self.is_busy = False
        if hasattr(self, "decrypt_progress"):
            self.decrypt_progress.stop()
            self.decrypt_progress.config(mode="determinate")
        if hasattr(self, "decrypt_action_btn"):
            self.decrypt_action_btn.config(state="normal")
        if ok:
            self._on_decrypt_success(payload)
        else:
            self._on_decrypt_error(source_path, payload)

    def _on_decrypt_success(self, saved_path):
        self.db.add_file_record(
            self.current_user, os.path.basename(saved_path), "Decrypted", "Success"
        )
        if hasattr(self, "decrypt_progress"):
            self.decrypt_progress["value"] = 100
        if hasattr(self, "decrypt_pass_entry"):
            self.decrypt_pass_entry.delete(0, tk.END)
            self.show_decrypt_pw_var.set(False)
            self.decrypt_pass_entry.config(show="*")
        if hasattr(self, "decrypt_status_label"):
            self.decrypt_status_label.config(
                text=f"Decrypted successfully: {saved_path}",
                bg=SUCCESS_BG,
                fg=SUCCESS_GREEN,
            )
        messagebox.showinfo(
            "Decryption Successful",
            f"File decrypted successfully!\n\nSaved at:\n{saved_path}",
        )

    def _on_decrypt_error(self, source_path, error_msg):
        self.db.add_file_record(
            self.current_user, os.path.basename(source_path), "Decrypted", "Failed"
        )
        if hasattr(self, "decrypt_progress"):
            self.decrypt_progress["value"] = 0
        if hasattr(self, "decrypt_status_label"):
            self.decrypt_status_label.config(text=error_msg, bg=ERROR_BG, fg=ERROR_RED)
        messagebox.showerror("Decryption Error", error_msg)

    # ------------------------------------------------------------------
    # Page 3: My Files History
    # ------------------------------------------------------------------

    def show_my_files_view(self):
        """Show the My Files history table (Filename, Operation, Date/Time, Status)."""
        self._set_active_nav("files")
        self._clear_content()
        card = self._make_card()

        top_row = tk.Frame(card, bg=WHITE)
        top_row.pack(fill="x", pady=(0, 14))

        tk.Label(
            top_row,
            text="📁  My Files History",
            font=("Segoe UI", 16, "bold"),
            bg=WHITE,
            fg=SIDEBAR_BG,
        ).pack(side="left")

        tk.Button(
            top_row,
            text="Clear History",
            command=self.clear_my_files,
            bg="#e2e8f0",
            fg=TEXT_DARK,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=12,
            pady=6,
        ).pack(side="right", padx=(8, 0))

        tk.Button(
            top_row,
            text="Refresh",
            command=self.refresh_my_files,
            bg=PRIMARY_BLUE,
            fg=WHITE,
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            cursor="hand2",
            padx=14,
            pady=6,
        ).pack(side="right")

        columns = ("filename", "operation", "date", "status")
        self.files_tree = ttk.Treeview(card, columns=columns, show="headings")
        self.files_tree.heading("filename", text="Filename")
        self.files_tree.heading("operation", text="Operation")
        self.files_tree.heading("date", text="Date and Time")
        self.files_tree.heading("status", text="Status")

        self.files_tree.column("filename", width=260, anchor="w")
        self.files_tree.column("operation", width=110, anchor="center")
        self.files_tree.column("date", width=165, anchor="center")
        self.files_tree.column("status", width=100, anchor="center")

        self.files_tree.pack(fill="both", expand=True)
        self.refresh_my_files()

    def refresh_my_files(self):
        """Load file history from SQLite into the table (passwords are never stored)."""
        if not hasattr(self, "files_tree"):
            return
        for item in self.files_tree.get_children():
            self.files_tree.delete(item)
        for row in self.db.get_all_files():
            self.files_tree.insert("", "end", values=row)

    def clear_my_files(self):
        if messagebox.askyesno("Clear History", "Clear all file history records?"):
            self.db.clear_history()
            self.refresh_my_files()

    # ------------------------------------------------------------------
    # Page 4: About & Exit
    # ------------------------------------------------------------------

    def show_about_view(self):
        """Show the About page describing the application and security model."""
        self._set_active_nav("about")
        self._clear_content()
        card = self._make_card()

        tk.Label(
            card,
            text="ℹ️  About Secure File Sharing",
            font=("Segoe UI", 16, "bold"),
            bg=WHITE,
            fg=SIDEBAR_BG,
        ).pack(anchor="w", pady=(0, 10))

        info_text = (
            "Secure File Sharing is a simple desktop utility for protecting files using\n"
            "password-based authenticated encryption.\n\n"
            "How Encryption Works:\n"
            "• Each encrypted file receives a new random 16-byte salt.\n"
            "• Your password is never stored anywhere—a cryptographic key is derived on\n"
            "  demand using PBKDF2HMAC (SHA-256, 310,000 iterations).\n"
            "• Files are encrypted with Fernet authenticated encryption and saved with a\n"
            "  .encrypted extension without modifying your original file.\n"
            "• Any wrong password or tampered ciphertext is detected automatically.\n\n"
            "Technologies Used:\n"
            "• Python 3  • Tkinter GUI  • SQLite (File History)  • Cryptography (Fernet)"
        )

        tk.Label(
            card,
            text=info_text,
            font=("Segoe UI", 10),
            bg="#f8fafc",
            fg=TEXT_DARK,
            justify="left",
            anchor="nw",
            padx=18,
            pady=18,
            highlightbackground="#bfdbfe",
            highlightthickness=1,
        ).pack(fill="both", expand=True)

    def handle_exit(self):
        """Close the application cleanly."""
        if self.is_busy:
            messagebox.showwarning(
                "Operation In Progress", "Please wait for the current file operation to finish."
            )
            return
        self.root.destroy()


def main():
    root = tk.Tk()
    SecureFileSharingApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
