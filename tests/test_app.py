"""Automated tests for Welcome screen, Blue/White Dashboard, and Fernet encryption."""

import os
import sys
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from database import Database  # noqa: E402
from encryption import decrypt_file, encrypt_file  # noqa: E402
from main import SecureFileSharingApp  # noqa: E402


class TestWelcomeAndPasswordEncryptionApp(unittest.TestCase):
    """Covers Welcome screen, navigation, and all encryption/decryption cases."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = self.tmp.name
        self.db_path = os.path.join(self.base, "test_app.db")
        self.encrypted_dir = os.path.join(self.base, "encrypted_files")

        self.root = tk.Tk()
        self.root.withdraw()
        self.app = SecureFileSharingApp(
            self.root,
            db_path=self.db_path,
            encrypted_dir=self.encrypted_dir,
        )

    def tearDown(self):
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        self.tmp.cleanup()

    def _enter_dashboard(self, username="Harshal", password="12345"):
        self.app.welcome_user_entry.insert(0, username)
        self.app.welcome_pass_entry.insert(0, password)
        self.assertTrue(self.app.handle_continue())
        self.assertEqual(self.app.welcome_banner_label.cget("text"), f"Welcome, {username}!")

    def test_welcome_screen_accepts_any_credentials_and_navigation_works(self):
        # No Register tab or users table should exist
        self.assertFalse(hasattr(self.app, "auth_notebook"))
        db = Database(self.db_path)
        with db._connect() as conn:
            tables = [
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            ]
        self.assertNotIn("users", tables)
        self.assertIn("files", tables)

        # Accepts any username & password (e.g., Harshal / 12345)
        self._enter_dashboard("Harshal", "12345")

        # Test all sidebar page switches
        self.app.show_decrypt_view()
        self.assertEqual(self.app.active_page, "decrypt")
        self.app.show_my_files_view()
        self.assertEqual(self.app.active_page, "files")
        self.app.show_about_view()
        self.assertEqual(self.app.active_page, "about")
        self.app.show_encrypt_view()
        self.assertEqual(self.app.active_page, "encrypt")

        # Exit button destroys root cleanly
        self.app.handle_exit()

    def test_jpg_encrypt_decrypt_wrong_password_and_history(self):
        self._enter_dashboard("Harshal", "12345")

        jpg_path = os.path.join(self.base, "photo.jpg")
        jpg_bytes = b"\xff\xd8\xff\xe0\x00\x10JFIF" + os.urandom(4096) + b"\xff\xd9"
        with open(jpg_path, "wb") as fh:
            fh.write(jpg_bytes)

        with patch("main.filedialog.askopenfilename", return_value=jpg_path):
            self.app.browse_encrypt_file()
        self.app.encrypt_pass_entry.insert(0, "Harshal@123")

        enc_jpg = os.path.join(self.encrypted_dir, "photo.jpg.encrypted")
        with patch("main.filedialog.asksaveasfilename", return_value=enc_jpg), \
                patch("main.messagebox.showinfo") as mock_ok:
            self.assertTrue(self.app.handle_encrypt_file(run_async=False))
            mock_ok.assert_called_once()

        # Original unchanged
        with open(jpg_path, "rb") as fh:
            self.assertEqual(fh.read(), jpg_bytes)

        # Wrong password -> friendly error, no output
        self.app.show_decrypt_view()
        with patch("main.filedialog.askopenfilename", return_value=enc_jpg):
            self.app.browse_decrypt_file()
        self.app.decrypt_pass_entry.insert(0, "WrongPassword123")
        bad_out = os.path.join(self.base, "bad.jpg")
        with patch("main.filedialog.asksaveasfilename", return_value=bad_out), \
                patch("main.messagebox.showerror") as mock_err:
            self.assertFalse(self.app.handle_decrypt_file(run_async=False))
            self.assertEqual(
                mock_err.call_args[0][1],
                "Incorrect password or corrupted encrypted file.",
            )
        self.assertFalse(os.path.exists(bad_out))

        # Correct password -> byte-for-byte match
        self.app.decrypt_pass_entry.delete(0, tk.END)
        self.app.decrypt_pass_entry.insert(0, "Harshal@123")
        dec_jpg = os.path.join(self.base, "decrypted_photo.jpg")
        with patch("main.filedialog.asksaveasfilename", return_value=dec_jpg), \
                patch("main.messagebox.showinfo"):
            self.assertTrue(self.app.handle_decrypt_file(run_async=False))
        with open(dec_jpg, "rb") as fh:
            self.assertEqual(fh.read(), jpg_bytes)

        # My Files table shows Filename, Operation, Date/Time, Status without passwords
        self.app.show_my_files_view()
        items = self.app.files_tree.get_children()
        self.assertEqual(len(items), 3)
        for item_id in items:
            vals = self.app.files_tree.item(item_id, "values")
            self.assertIn(vals[1], ("Encrypted", "Decrypted"))
            self.assertNotIn("Harshal@123", str(vals))
            self.assertNotIn("12345", str(vals))

    def test_pdf_txt_restart_and_special_character_password(self):
        pdf_path = os.path.join(self.base, "doc.pdf")
        pdf_bytes = b"%PDF-1.4\n" + os.urandom(1024)
        with open(pdf_path, "wb") as fh:
            fh.write(pdf_bytes)

        txt_path = os.path.join(self.base, "note.txt")
        txt_bytes = b"Hello world!\nLine 2"
        with open(txt_path, "wb") as fh:
            fh.write(txt_bytes)

        pw = "P@ss!#%&*()_+-={}[]|:'<>,.?/~ 99"
        pdf_enc = os.path.join(self.encrypted_dir, "doc.pdf.encrypted")
        txt_enc = os.path.join(self.encrypted_dir, "note.txt.encrypted")
        encrypt_file(pdf_path, pdf_enc, pw)
        encrypt_file(txt_path, txt_enc, pw)

        # Simulate app restart with any new username
        self.root.destroy()
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = SecureFileSharingApp(
            self.root, db_path=self.db_path, encrypted_dir=self.encrypted_dir
        )
        self._enter_dashboard("Evaluator", "any_pw")
        self.app.show_decrypt_view()

        for enc_f, out_name, expected in [
            (pdf_enc, "out.pdf", pdf_bytes),
            (txt_enc, "out.txt", txt_bytes),
        ]:
            out_path = os.path.join(self.base, out_name)
            with patch("main.filedialog.askopenfilename", return_value=enc_f):
                self.app.browse_decrypt_file()
            self.app.decrypt_pass_entry.delete(0, tk.END)
            self.app.decrypt_pass_entry.insert(0, pw)
            with patch("main.filedialog.asksaveasfilename", return_value=out_path), \
                    patch("main.messagebox.showinfo"):
                self.assertTrue(self.app.handle_decrypt_file(run_async=False))
            with open(out_path, "rb") as fh:
                self.assertEqual(fh.read(), expected)


if __name__ == "__main__":
    unittest.main(verbosity=2)
