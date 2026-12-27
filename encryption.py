"""Password-based Fernet file encryption and decryption utilities.

Every encrypted file uses a fresh random 16-byte salt and derives a Fernet key
from the entered password using PBKDF2HMAC with SHA-256 (310,000 iterations).
No separate .key files or database passwords are used.
"""

import base64
import os
import shutil
import tempfile

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


MAGIC_HEADER = b"SFSE_PW1"
SALT_SIZE = 16
PBKDF2_ITERATIONS = 310_000


def derive_fernet_key(password, salt):
    """Derive a 32-byte URL-safe Base64 Fernet key from password and salt."""
    if not password:
        raise ValueError("Password cannot be empty.")
    if not salt or len(salt) != SALT_SIZE:
        raise ValueError("Invalid salt length.")

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    raw_key = kdf.derive(password.encode("utf-8"))
    return base64.urlsafe_b64encode(raw_key)


def _validate_paths(input_path, output_path):
    """Validate source and destination paths and prevent overwriting the input."""
    if not input_path or not os.path.exists(input_path):
        raise FileNotFoundError(f"Input file not found: {input_path}")
    if not os.path.isfile(input_path):
        raise ValueError(f"Selected path is not a file: {input_path}")
    if not output_path:
        raise ValueError("Output file path cannot be empty.")
    if os.path.abspath(input_path) == os.path.abspath(output_path):
        raise ValueError("Output path cannot be the same as the original file.")

    out_dir = os.path.dirname(os.path.abspath(output_path))
    if out_dir:
        try:
            os.makedirs(out_dir, exist_ok=True)
        except PermissionError as exc:
            raise PermissionError(
                f"Permission denied creating output folder '{out_dir}'. "
                "Please choose a different save location."
            ) from exc


def _read_binary_file(file_path):
    """Open and read a file in binary mode with friendly Windows/OneDrive errors."""
    try:
        with open(file_path, "rb") as src:
            return src.read()
    except PermissionError as exc:
        raise PermissionError(
            f"Permission denied while reading '{file_path}'.\n"
            "The file may be locked by another program, protected by folder permissions, "
            "or stored as an online-only OneDrive file. Please ensure the file is "
            "available offline or copy it to an accessible folder."
        ) from exc
    except OSError as exc:
        raise OSError(f"Unable to read file '{file_path}': {exc}") from exc


def _write_binary_safe(output_path, data):
    """Write bytes safely using a temporary file and shutil.move."""
    out_dir = os.path.dirname(os.path.abspath(output_path))
    try:
        fd, tmp_path = tempfile.mkstemp(prefix="sfse_", dir=out_dir)
        os.close(fd)
    except PermissionError as exc:
        raise PermissionError(
            f"Permission denied while saving to '{output_path}'. "
            "Please select a different output location."
        ) from exc

    try:
        with open(tmp_path, "wb") as dst:
            dst.write(data)
        shutil.move(tmp_path, output_path)
    except PermissionError as exc:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise PermissionError(
            f"Permission denied while saving to '{output_path}'. "
            "The target file may be open or read-only. Please choose a different location."
        ) from exc
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def encrypt_file(input_path, output_path, password):
    """Encrypt a file using a password-derived Fernet key and a random 16-byte salt."""
    if not password:
        raise ValueError("Please enter an encryption password.")

    _validate_paths(input_path, output_path)
    if not output_path.lower().endswith(".encrypted"):
        output_path = f"{output_path}.encrypted"
    if os.path.abspath(input_path) == os.path.abspath(output_path):
        raise ValueError("Cannot overwrite the original file.")

    plaintext = _read_binary_file(input_path)
    salt = os.urandom(SALT_SIZE)
    key = derive_fernet_key(password, salt)
    encrypted_token = Fernet(key).encrypt(plaintext)

    # Store magic header + 16-byte random salt + Fernet token together
    payload = MAGIC_HEADER + salt + encrypted_token
    _write_binary_safe(output_path, payload)
    return output_path


def decrypt_file(input_path, output_path, password):
    """Decrypt a password-encrypted file using the salt stored inside it."""
    if not password:
        raise ValueError("Please enter the decryption password.")

    _validate_paths(input_path, output_path)
    raw_data = _read_binary_file(input_path)

    min_size = len(MAGIC_HEADER) + SALT_SIZE + 1
    if len(raw_data) < min_size or not raw_data.startswith(MAGIC_HEADER):
        raise ValueError("Incorrect password or corrupted encrypted file.")

    salt_start = len(MAGIC_HEADER)
    salt_end = salt_start + SALT_SIZE
    salt = raw_data[salt_start:salt_end]
    encrypted_token = raw_data[salt_end:]

    key = derive_fernet_key(password, salt)
    try:
        plaintext = Fernet(key).decrypt(encrypted_token)
    except (InvalidToken, Exception) as exc:
        raise ValueError("Incorrect password or corrupted encrypted file.") from exc

    _write_binary_safe(output_path, plaintext)
    return output_path
