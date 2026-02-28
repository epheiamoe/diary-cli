"""
Dependency checking for Diary CLI.
"""

import shutil
import subprocess
import sys
from typing import List, Tuple

from diary.config import get_config
from diary.editor import check_editor


class CheckResult:
    """Result of a dependency check."""
    
    def __init__(self, name: str, is_ok: bool, message: str,
                 suggestion: str = ""):
        self.name = name
        self.is_ok = is_ok
        self.message = message
        self.suggestion = suggestion


def check_git() -> CheckResult:
    """Check if git is available."""
    git_path = shutil.which("git")
    
    if git_path is None:
        return CheckResult(
            name="Git",
            is_ok=False,
            message="Git not found",
            suggestion="Install Git from https://git-scm.com/"
        )
    
    try:
        result = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        version = result.stdout.strip()
        return CheckResult(
            name="Git",
            is_ok=True,
            message=f"{version} at {git_path}",
            suggestion=""
        )
    except subprocess.CalledProcessError as e:
        return CheckResult(
            name="Git",
            is_ok=False,
            message=f"Git check failed: {e}",
            suggestion="Reinstall Git"
        )


def check_python_version() -> CheckResult:
    """Check Python version."""
    version = sys.version_info
    version_str = f"{version.major}.{version.minor}.{version.micro}"
    
    if version.major >= 3 and version.minor >= 8:
        return CheckResult(
            name="Python",
            is_ok=True,
            message=f"Python {version_str}",
            suggestion=""
        )
    else:
        return CheckResult(
            name="Python",
            is_ok=False,
            message=f"Python {version_str} (requires 3.8+)",
            suggestion="Upgrade Python to 3.8 or later"
        )


def check_cryptography() -> CheckResult:
    """Check if cryptography library is available."""
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        import cryptography
        return CheckResult(
            name="Cryptography",
            is_ok=True,
            message=f"cryptography {cryptography.__version__}",
            suggestion=""
        )
    except ImportError:
        return CheckResult(
            name="Cryptography",
            is_ok=False,
            message="cryptography library not found",
            suggestion="Install with: pip install cryptography"
        )


def check_yaml() -> CheckResult:
    """Check if PyYAML is available."""
    try:
        import yaml
        return CheckResult(
            name="PyYAML",
            is_ok=True,
            message="PyYAML is available",
            suggestion=""
        )
    except ImportError:
        return CheckResult(
            name="PyYAML",
            is_ok=False,
            message="PyYAML library not found",
            suggestion="Install with: pip install PyYAML"
        )


def check_click() -> CheckResult:
    """Check if click is available."""
    try:
        import click
        return CheckResult(
            name="Click",
            is_ok=True,
            message=f"Click {click.__version__}",
            suggestion=""
        )
    except ImportError:
        return CheckResult(
            name="Click",
            is_ok=False,
            message="Click library not found",
            suggestion="Install with: pip install click"
        )


def check_editor_config() -> CheckResult:
    """Check configured editor."""
    editor = get_config().get("editor", "vim")
    is_ok, message = check_editor(editor)
    
    if is_ok:
        return CheckResult(
            name="Editor",
            is_ok=True,
            message=f"{editor}: {message}",
            suggestion=""
        )
    else:
        return CheckResult(
            name="Editor",
            is_ok=False,
            message=f"{editor}: {message}",
            suggestion=f"Install {editor} or change with: diary config --global editor <editor>"
        )


def check_openssl() -> CheckResult:
    """Check if openssl is available (optional)."""
    openssl_path = shutil.which("openssl")
    
    if openssl_path:
        try:
            result = subprocess.run(
                ["openssl", "version"],
                capture_output=True,
                text=True,
                check=True
            )
            version = result.stdout.strip()
            return CheckResult(
                name="OpenSSL",
                is_ok=True,
                message=f"{version} at {openssl_path}",
                suggestion=""
            )
        except subprocess.CalledProcessError:
            pass
    
    return CheckResult(
        name="OpenSSL",
        is_ok=True,  # Optional, so still OK
        message="OpenSSL not found (optional, using Python cryptography)",
        suggestion=""
    )


def run_all_checks() -> List[CheckResult]:
    """Run all dependency checks."""
    checks = [
        check_python_version(),
        check_git(),
        check_cryptography(),
        check_yaml(),
        check_click(),
        check_editor_config(),
        check_openssl(),
    ]
    return checks


def print_check_results(results: List[CheckResult]) -> bool:
    """
    Print check results.
    
    Returns:
        True if all checks passed, False otherwise
    """
    all_ok = True
    
    print("Diary CLI Dependency Check")
    print("=" * 50)
    
    for result in results:
        status = "[OK]" if result.is_ok else "[FAIL]"
        print(f"{status} {result.name}: {result.message}")
        
        if not result.is_ok:
            all_ok = False
            if result.suggestion:
                print(f"  → {result.suggestion}")
    
    print("=" * 50)
    
    if all_ok:
        print("All dependencies are satisfied!")
    else:
        print("Some dependencies are missing. Please install them.")
    
    return all_ok
