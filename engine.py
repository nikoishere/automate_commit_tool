"""Core commit engine — creates backdated commits in a target git repo."""

import os
import random
import shutil
import subprocess
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable

from messages import random_message


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _random_time_on(day: date) -> datetime:
    """Return a random datetime during typical working hours on *day*."""
    # Bias toward morning/afternoon (9 AM – 7 PM), with some evening stragglers
    hour = random.choices(
        range(9, 23),
        weights=[3, 5, 7, 8, 8, 7, 6, 5, 4, 3, 2, 2, 2, 1],
        k=1,
    )[0]
    minute = random.randint(0, 59)
    second = random.randint(0, 59)
    return datetime(day.year, day.month, day.day, hour, minute, second)


def _iso(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S")


# ---------------------------------------------------------------------------
# Main engine
# ---------------------------------------------------------------------------

class CommitEngine:
    def __init__(self, repo_path: str):
        self.repo_path = Path(repo_path).expanduser().resolve()
        self._activity_file = self.repo_path / ".activity"

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def ensure_repo(self, remote_url: str | None = None) -> None:
        """Initialize git repo and optionally add a remote."""
        self.repo_path.mkdir(parents=True, exist_ok=True)
        git_dir = self.repo_path / ".git"
        if not git_dir.exists():
            self._git("init")
            self._git("checkout", "-b", "main")

        if remote_url:
            try:
                self._git("remote", "get-url", "origin")
                # Already has origin — update it
                self._git("remote", "set-url", "origin", remote_url)
            except subprocess.CalledProcessError:
                self._git("remote", "add", "origin", remote_url)

        # Create the activity file if it doesn't exist
        if not self._activity_file.exists():
            self._activity_file.write_text("# activity log\n")
            self._stage_and_commit("initial commit", datetime.now())

    # ------------------------------------------------------------------
    # Commit generation
    # ------------------------------------------------------------------

    def generate(
        self,
        start: date,
        end: date,
        min_per_day: int,
        max_per_day: int,
        skip_weekends: bool,
        progress_cb: Callable[[date, int], None] | None = None,
    ) -> int:
        """Create backdated commits for every qualifying day in [start, end]."""
        total = 0
        current = start

        while current <= end:
            if skip_weekends and current.weekday() >= 5:  # 5=Sat, 6=Sun
                current += timedelta(days=1)
                continue

            count = random.randint(min_per_day, max_per_day)

            # Generate distinct timestamps for the day and sort them
            times = sorted(_random_time_on(current) for _ in range(count))

            for dt in times:
                msg = random_message()
                self._stage_and_commit(msg, dt)
                total += 1

            if progress_cb:
                progress_cb(current, count)

            current += timedelta(days=1)

        return total

    # ------------------------------------------------------------------
    # Pattern generation (contribution graph art)
    # ------------------------------------------------------------------

    def reset(self, remote_url: str | None = None) -> None:
        """Wipe the git history for a clean slate (keeps remote config)."""
        # Preserve existing remote URL if the repo already exists
        if remote_url is None:
            try:
                remote_url = self._git("remote", "get-url", "origin")
            except (subprocess.CalledProcessError, FileNotFoundError):
                pass

        git_dir = self.repo_path / ".git"
        if git_dir.exists():
            shutil.rmtree(git_dir)

        if self._activity_file.exists():
            self._activity_file.unlink()

        self.ensure_repo(remote_url=remote_url)

    def generate_pattern(
        self,
        text: str,
        start_sunday: date,
        commits_per_pixel: int = 200,
        bg_commits: int = 1,
        total_cols: int = 52,
        progress_cb: Callable[[date, int], None] | None = None,
    ) -> int:
        """
        Draw *text* on the GitHub contribution graph.

        Active cells (lit pixels) get *commits_per_pixel* commits → darkest green.
        All other days in the 52-week grid get *bg_commits* commits → lightest green.
        This creates a clean uniform canvas so the pattern stands out even when
        the user has other GitHub activity in the background.

        *start_sunday* must be a Sunday — it anchors column 0 of the grid.
        text_row 0-4  →  GitHub rows 1-5  (Mon-Fri)
        col 0-51      →  52 weeks

        Text shorter than *total_cols* is automatically centered.
        """
        from pixel_font import active_cells as compute_active_cells, grid_width

        cells = compute_active_cells(text)

        # Center the text horizontally within the graph
        width = grid_width(text)
        col_offset = max(0, (total_cols - width) // 2)

        # Build the full date→commit-count map for all 52×7 days
        date_map: dict[date, int] = {}

        # Background: 1 commit on every day in the 52-week grid (Mon–Sun)
        if bg_commits > 0:
            for col in range(total_cols):
                for row in range(7):
                    d = start_sunday + timedelta(days=col * 7 + row)
                    date_map[d] = bg_commits

        # Pattern: overwrite active cells with high commit count
        for text_row, col in cells:
            github_row = text_row + 1            # 1=Mon … 5=Fri
            target = start_sunday + timedelta(days=(col + col_offset) * 7 + github_row)
            date_map[target] = commits_per_pixel

        total = 0
        all_days = sorted(date_map)
        for target_date in all_days:
            count = date_map[target_date]
            # Spread commits evenly across a 9-hour window (9 AM–6 PM)
            # Each slot gets its own sub-window so timestamps never collide
            window = 9 * 3600
            slot = max(1, window // count)
            times = sorted(
                datetime(target_date.year, target_date.month, target_date.day, 9, 0, 0)
                + timedelta(seconds=i * slot + random.randint(0, slot - 1))
                for i in range(count)
            )
            for dt in times:
                self._stage_and_commit(random_message(), dt)
                total += 1

            if progress_cb:
                progress_cb(target_date, count)

        return total

    # ------------------------------------------------------------------
    # Push
    # ------------------------------------------------------------------

    def push(self, force: bool = False) -> None:
        args = ["push", "-u", "origin", "main"]
        if force:
            args.append("--force")
        self._git(*args)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _stage_and_commit(self, message: str, dt: datetime) -> None:
        # Append a unique line to the activity file so every commit has a diff
        timestamp_str = dt.strftime("%Y-%m-%d %H:%M:%S")
        with self._activity_file.open("a") as f:
            f.write(f"{timestamp_str} — {message}\n")

        self._git("add", str(self._activity_file))

        env = {
            **os.environ,
            "GIT_AUTHOR_DATE": _iso(dt),
            "GIT_COMMITTER_DATE": _iso(dt),
        }
        self._git("commit", "-m", message, env=env)

    def _git(self, *args: str, env: dict | None = None) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=str(self.repo_path),
            capture_output=True,
            text=True,
            env=env,
            check=True,
        )
        return result.stdout.strip()
