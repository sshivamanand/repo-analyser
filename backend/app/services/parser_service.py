import os
from dataclasses import dataclass

from app.config import settings

IGNORED_DIRS = {
    ".git", "node_modules", "venv", ".venv", "__pycache__", "dist", "build",
    ".next", "vendor", "target", ".idea", ".vscode", "coverage", "egg-info",
}

IGNORED_FILE_SUFFIXES = (
    ".lock", ".min.js", ".min.css", ".map",
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico", ".webp",
    ".woff", ".woff2", ".ttf", ".eot",
    ".zip", ".tar", ".gz", ".pdf", ".so", ".dylib", ".dll", ".exe",
)

# Auto-generated manifests that don't end in ".lock" but are equally low-value for RAG
# (bulk noise, no real logic) - would otherwise slip through the suffix check above.
IGNORED_FILENAMES = {
    "package-lock.json", "pnpm-lock.yaml", "composer.lock", "Cargo.lock", "poetry.lock",
}

EXTENSION_TO_LANGUAGE = {
    ".py": "python", ".js": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".go": "go", ".java": "java",
    ".rb": "ruby", ".rs": "rust", ".c": "c", ".h": "c", ".cpp": "cpp",
    ".hpp": "cpp", ".cs": "csharp", ".php": "php", ".swift": "swift",
    ".kt": "kotlin", ".md": "markdown", ".json": "json", ".yaml": "yaml",
    ".yml": "yaml", ".sql": "sql", ".sh": "shell", ".html": "html", ".css": "css",
}


@dataclass
class SourceFile:
    path: str  # relative to repo root
    language: str | None
    text: str


def language_for(path: str) -> str | None:
    _, ext = os.path.splitext(path)
    return EXTENSION_TO_LANGUAGE.get(ext.lower())


def _is_included(path: str) -> bool:
    if os.path.basename(path) in IGNORED_FILENAMES:
        return False
    if path.endswith(IGNORED_FILE_SUFFIXES):
        return False
    return language_for(path) is not None


def walk_source_files(root_dir: str) -> list[SourceFile]:
    """Walk `root_dir`, skipping ignored dirs, returning readable text source files."""
    results: list[SourceFile] = []

    for current_dir, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS]

        for filename in filenames:
            abs_path = os.path.join(current_dir, filename)
            rel_path = os.path.relpath(abs_path, root_dir)

            if not _is_included(rel_path):
                continue

            try:
                if os.path.getsize(abs_path) > settings.max_file_size_bytes:
                    continue
                with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
                    text = f.read()
            except OSError:
                continue

            if not text.strip():
                continue

            results.append(SourceFile(path=rel_path, language=language_for(rel_path), text=text))

    return results
