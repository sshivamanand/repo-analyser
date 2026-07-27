import shutil
import tempfile
from contextlib import contextmanager

from git import GitCommandError, Repo


class CloneError(Exception):
    pass


@contextmanager
def clone_repo(url: str):
    """Shallow-clone `url` into a temp dir, yield the path, then delete it."""
    tmp_dir = tempfile.mkdtemp(prefix="codelens-")
    try:
        try:
            Repo.clone_from(url, tmp_dir, depth=1, single_branch=True)
        except GitCommandError as exc:
            raise CloneError(f"Failed to clone {url}: {exc}") from exc
        yield tmp_dir
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
