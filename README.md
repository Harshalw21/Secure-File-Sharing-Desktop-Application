# Secure File Sharing Desktop Application

A simple, modern Python desktop application for password-based file encryption and decryption using **Tkinter**, **SQLite**, and **Cryptography (`Fernet` + `PBKDF2HMAC`)**.

---

## Workflow

```text
OPEN APPLICATION → ENTER ANY USERNAME & PASSWORD → CONTINUE → DASHBOARD → ENCRYPT OR DECRYPT FILE
```

No user registration or database authentication is required—the Welcome screen simply greets you on the dashboard (`Welcome, <username>!`), and your password is never saved anywhere.

---

## Features

- **Modern Blue & White Welcome Screen**
  - Accepts any username and password (never validated against or stored in SQLite).
  - Includes a Show/Hide Password toggle and large **Continue** button.
- **Professional Dashboard**
  - Sidebar navigation with **Encrypt File**, **Decrypt File**, **My Files**, **About**, and **Exit**.
- **Password-Based File Encryption**
  - Select any file, enter a password (letters, numbers, special symbols), and save the `.encrypted` file at your chosen location.
  - Uses `PBKDF2HMAC` (SHA-256, 310,000 iterations) with a fresh random 16-byte salt stored inside each encrypted file.
  - Displays a progress bar and success notification without modifying or deleting the original file.
- **Password-Based File Decryption**
  - Select an `.encrypted` file, enter the encryption password, and save the restored file.
  - Works across application restarts with no external `.key` files.
  - Displays `"Incorrect password or corrupted encrypted file."` when an incorrect password is entered.
- **My Files History**
  - Displays **Filename**, **Operation** (`Encrypted` / `Decrypted`), **Date and Time**, and **Status** (`Success` / `Failed`) in SQLite without ever storing passwords.

---

## Technologies Used

- **Python 3** — Core programming language
- **Tkinter** — Desktop GUI
- **SQLite (`sqlite3`)** — Local file history table
- **Cryptography (`Fernet` + `PBKDF2HMAC`)** — Password-based authenticated encryption
- **OS & shutil** — Safe binary file handling

---

## Project Structure

```text
secure-file-sharing/
├── main.py              # Modern Blue & White Tkinter GUI
├── database.py          # SQLite helper for My Files history
├── encryption.py        # PBKDF2HMAC + Fernet password-based file encryption
├── requirements.txt     # Python dependency (cryptography)
├── README.md            # Project documentation
├── .gitignore           # Excludes cache, database, and encrypted files
├── run.bat              # Windows one-click launcher
├── encrypted_files/     # Default save directory for .encrypted files
└── tests/
    └── test_app.py      # Automated GUI & encryption tests
```

---

## Installation & Execution (Windows)

### Option 1: Double-Click Launcher
Double-click **`run.bat`**.

### Option 2: Run from Terminal
```powershell
python -m pip install -r requirements.txt
python main.py
```

---

## Running Automated Tests

```powershell
python -m unittest discover -s tests -v
```

---

## Screenshots

| Welcome Screen | Encrypt File Page |
|---|---|
| ![Welcome Screen](docs/screenshots/welcome.png) | ![Encrypt File](docs/screenshots/encrypt_file.png) |

| Decrypt File Page | My Files History |
|---|---|
| ![Decrypt File](docs/screenshots/decrypt_file.png) | ![My Files](docs/screenshots/my_files.png) |
