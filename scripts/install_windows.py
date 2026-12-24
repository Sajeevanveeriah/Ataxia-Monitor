"""Compile the two libraries needed for the pinned Pillow source on Windows x64."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.request import urlretrieve


@contextmanager
def library(repo, tag, digest, name, options):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        archive = root / "source.tar.gz"
        urlretrieve(f"https://codeload.github.com/{repo}/tar.gz/{tag}", archive)
        if sha256(archive.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Source checksum mismatch for {repo} {tag}")
        with tarfile.open(archive) as tar:
            tar.extractall(root, filter="data")
        src, = (path for path in root.iterdir() if path.is_dir())
        dest = root / "install"
        subprocess.run(["cmake", "-S", src, "-B", root / "build", "-A", "x64",
                        f"-DCMAKE_INSTALL_PREFIX={dest}", *options], check=True)
        subprocess.run(["cmake", "--build", root / "build", "--config", "Release",
                        "--parallel", "4", "--target", "install"], check=True)
        static, = (dest / "lib").glob("*.lib")
        if static.name != name:
            shutil.copyfile(static, static.with_name(name))
        yield dest


if __name__ == "__main__":
    os.environ.setdefault("PROCESSOR_ARCHITECTURE", platform.machine())
    with library("madler/zlib", "v1.4",
                 "4331355048e286908260fdbeaa0b8cf75ceaf2907c75855a093a6487c7032aaa",
                 "zlib.lib", ["-DZLIB_BUILD_SHARED=OFF", "-DZLIB_BUILD_TESTING=OFF"]) as zlib, \
         library("libjpeg-turbo/libjpeg-turbo", "3.2.2",
                 "4472c52069c5e42ceb073ecf56cfb88c832227c7e04a6d2b53fe32cd47c7e4d9",
                 "jpeg.lib", ["-DENABLE_SHARED=OFF", "-DWITH_SIMD=OFF", "-DWITH_CRT_DLL=ON",
                              "-DWITH_TURBOJPEG=OFF", "-DWITH_TESTS=OFF"]) as jpeg:
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements-dev.txt"],
                       env={**os.environ, "ZLIB_ROOT": str(zlib), "JPEG_ROOT": str(jpeg)},
                       check=True)
