import shutil
import tempfile
from contextlib import contextmanager

from git import GitCommandError, Repo

_CLONE_TIMEOUT_SECONDS = 60


class CloneError(Exception):
    pass


def _friendly_message(url: str, exc: GitCommandError) -> str:
    detail = str(exc).lower()

    if "not found" in detail:
        return (
            f"Repository not found: {url}. Double-check the URL - if it's private, "
            "this tool can only index public repositories right now."
        )
    if "terminal prompts disabled" in detail or "authentication" in detail or "permission denied" in detail:
        return f"Couldn't access {url} - this looks like a private repository, which isn't supported yet."
    if "could not resolve host" in detail or "unable to access" in detail:
        return "Couldn't reach GitHub. Check the repository URL and try again."
    if "timed out" in detail or "timeout" in detail:
        return f"Cloning {url} took too long and was cancelled - it may be unusually large."
    return f"Failed to clone {url}. Check that the URL points to a valid public GitHub repository."


@contextmanager
def clone_repo(url: str):
    """Shallow-clone `url` into a temp dir, yield the path, then delete it."""
    tmp_dir = tempfile.mkdtemp(prefix="codelens-")
    try:
        try:
            Repo.clone_from(
                url,
                tmp_dir,
                depth=1,
                single_branch=True,
                env={"GIT_TERMINAL_PROMPT": "0"},  # fail fast instead of hanging on a credential prompt
                kill_after_timeout=_CLONE_TIMEOUT_SECONDS,
            )
        except GitCommandError as exc:
            raise CloneError(_friendly_message(url, exc)) from exc
        yield tmp_dir
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
