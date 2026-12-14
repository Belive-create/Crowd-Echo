r"""Exports a clean, GitHub-ready copy of CrowdEcho to D:\CrowdEcho-GitHub
excluding venv, node_modules, caches, *.pt, *.db, and dist so the entire project
can be dragged and dropped onto GitHub.com in a single upload.
"""
import os
import shutil

SRC_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST_ROOT = "D:\\CrowdEcho-GitHub"

SKIP_DIRS = {
    "venv",
    "node_modules",
    "dist",
    ".cache",
    "__pycache__",
    ".pytest_cache",
    ".git",
    "raw_videos",
}
SKIP_EXTS = {".pt", ".db", ".sqlite3", ".pyc", ".pyo", ".onnx_tmp"}
SKIP_FILES = {"powershell.bat", "nul"}


def export_github_bundle(src: str = SRC_ROOT, dst: str = DEST_ROOT):
    if os.path.exists(dst):
        shutil.rmtree(dst)
    os.makedirs(dst, exist_ok=True)

    copied = 0
    total_bytes = 0

    for root, dirs, files in os.walk(src):
        # Skip excluded directories in-place
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

        rel_dir = os.path.relpath(root, src)
        # Skip files inside data/uploads except .gitkeep
        is_uploads = rel_dir.replace("\\", "/") == "data/uploads"

        for fname in files:
            if fname in SKIP_FILES:
                continue
            if is_uploads and fname != ".gitkeep":
                continue
            ext = os.path.splitext(fname)[1].lower()
            if ext in SKIP_EXTS:
                continue

            src_file = os.path.join(root, fname)
            dst_dir = dst if rel_dir == "." else os.path.join(dst, rel_dir)
            os.makedirs(dst_dir, exist_ok=True)
            dst_file = os.path.join(dst_dir, fname)
            shutil.copy2(src_file, dst_file)
            copied += 1
            total_bytes += os.path.getsize(dst_file)

    print(f"Exported {copied} files ({round(total_bytes / 1024 / 1024, 2)} MB) to {dst}")


if __name__ == "__main__":
    export_github_bundle()
