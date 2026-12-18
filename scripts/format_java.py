"""Format Java files passed by pre-commit using Google Java Format (AOSP)."""

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

VERSION = "1.22.0"
SHA256 = "16b2a1ee938686c8b1d88abf19eb83dfd0d623cee9de6fc6d09980214f816d3f"
JAR = f"google-java-format-{VERSION}-all-deps.jar"
BASE = "https://repo.maven.apache.org/maven2/com/google/googlejavaformat/google-java-format"
URL = f"{BASE}/{VERSION}/{JAR}"


def verify(path: Path) -> None:
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != SHA256:
            raise ValueError(f"SHA-256 mismatch for {path}")


def formatter() -> Path:
    cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache") / "android-cookbook"
    jar = cache / JAR
    if jar.exists():
        try:
            verify(jar)
        except ValueError as exc:
            raise ValueError(f"{exc}. Remove the cached JAR and retry.") from exc
        return jar

    cache.mkdir(parents=True, exist_ok=True)
    # Publish only a complete, verified download to the shared cache.
    with TemporaryDirectory(dir=cache) as tmp:
        download = Path(tmp) / JAR
        with urlopen(URL, timeout=30) as response, download.open("wb") as temp:
            shutil.copyfileobj(response, temp)
        verify(download)
        download.replace(jar)
    return jar


def main(files: list[str]) -> int:
    if not files:
        return 0
    java = shutil.which("java")
    if not java:
        sys.exit("Java not found. Install JDK 17 and add java to PATH.")
    try:
        command = [java, "-jar", str(formatter()), "--aosp", "--replace"]
        return subprocess.call(
            [*command, "--skip-reflowing-long-strings", *map(os.path.abspath, files)]
        )
    except (OSError, ValueError) as exc:
        sys.exit(f"google-java-format: {exc}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
