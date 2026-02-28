"""
Editor integration for Diary CLI.
"""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

from diary.config import get_config


class EditorError(Exception):
    """Editor-related error."""
    pass


def get_default_editor() -> str:
    """Get default editor from environment or config."""
    # Check environment variable
    editor = os.environ.get("EDITOR")
    if editor:
        return editor
    
    # Check config
    editor = get_config().get("editor", "vim")
    return editor


def open_editor(file_path: Path, editor: Optional[str] = None,
                line: Optional[int] = None) -> None:
    """
    Open a file in editor.
    
    Args:
        file_path: Path to file
        editor: Editor command (uses default if not specified)
        line: Optional line number to jump to
    """
    if editor is None:
        editor = get_default_editor()
    
    # Build command
    if editor.lower() == "edit" and os.name == "nt":
        # Windows Edit command
        cmd = ["powershell", "-Command",
               "Import-Module Microsoft.PowerShell.ConsoleGuiTools; Edit",
               str(file_path)]
    elif " " in editor:
        # Editor with arguments
        cmd = editor.split() + [str(file_path)]
    else:
        cmd = [editor, str(file_path)]
    
    # Add line number if supported
    if line and editor in ["vim", "vi", "nvim"]:
        cmd.insert(1, f"+{line}")
    
    # Run editor
    try:
        result = subprocess.run(cmd, check=False)
        if result.returncode != 0:
            raise EditorError(f"Editor exited with code {result.returncode}")
    except FileNotFoundError:
        raise EditorError(f"Editor not found: {editor}")


def edit_content(initial_content: str = "",
                 editor: Optional[str] = None,
                 file_extension: str = ".md") -> str:
    """
    Edit content in a temporary file.
    
    Args:
        initial_content: Initial content to edit
        editor: Editor command
        file_extension: File extension for temp file
    
    Returns:
        Edited content
    """
    with tempfile.NamedTemporaryFile(
        mode="w+",
        suffix=file_extension,
        delete=False,
        encoding="utf-8"
    ) as f:
        f.write(initial_content)
        temp_path = Path(f.name)
    
    try:
        open_editor(temp_path, editor)
        
        with open(temp_path, "r", encoding="utf-8") as f:
            return f.read()
    finally:
        # Clean up
        temp_path.unlink(missing_ok=True)


def edit_encrypted_file(encrypted_path: Path, key: bytes,
                        editor: Optional[str] = None) -> bool:
    """
    Edit an encrypted file securely.
    
    Args:
        encrypted_path: Path to encrypted file
        key: Encryption key
        editor: Editor command
    
    Returns:
        True if file was modified, False otherwise
    """
    from diary.crypto import decrypt_data, encrypt_data, secure_delete
    
    # Read encrypted content
    with open(encrypted_path, "rb") as f:
        encrypted_data = f.read()
    
    # Decrypt
    plaintext = decrypt_data(encrypted_data, key)
    initial_content = plaintext.decode("utf-8")
    
    # Create secure temp file
    with tempfile.NamedTemporaryFile(
        mode="w+",
        suffix=".md",
        delete=False,
        encoding="utf-8"
    ) as f:
        f.write(initial_content)
        temp_path = Path(f.name)
    
    try:
        # Open editor
        open_editor(temp_path, editor)
        
        # Read edited content
        with open(temp_path, "r", encoding="utf-8") as f:
            new_content = f.read()
        
        # Check if changed
        if new_content == initial_content:
            return False
        
        # Re-encrypt
        encrypted = encrypt_data(new_content.encode("utf-8"), key)
        
        with open(encrypted_path, "wb") as f:
            f.write(encrypted)
        
        return True
    
    finally:
        # Securely delete temp file
        secure_delete(temp_path)


def check_editor(editor: Optional[str] = None) -> tuple:
    """
    Check if editor is available.
    
    Args:
        editor: Editor to check (uses default if not specified)
    
    Returns:
        Tuple of (is_available, message)
    """
    if editor is None:
        editor = get_default_editor()
    
    # Handle Windows Edit command
    if editor.lower() == "edit" and os.name == "nt":
        try:
            result = subprocess.run(
                ["powershell", "-Command",
                 "Get-Module -ListAvailable Microsoft.PowerShell.ConsoleGuiTools"],
                capture_output=True,
                check=False
            )
            if result.returncode == 0:
                return (True, "Windows Edit command is available")
            else:
                return (False, "Microsoft.PowerShell.ConsoleGuiTools module not found. "
                        "Install with: Install-Module Microsoft.PowerShell.ConsoleGuiTools")
        except FileNotFoundError:
            return (False, "PowerShell not found")
    
    # Check regular editor
    editor_cmd = editor.split()[0]
    
    try:
        result = subprocess.run(
            [editor_cmd, "--version"],
            capture_output=True,
            check=False
        )
        return (True, f"{editor_cmd} is available")
    except FileNotFoundError:
        return (False, f"{editor_cmd} not found in PATH")
