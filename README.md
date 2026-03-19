# autocommit

Generate backdated commits to fill your GitHub contribution graph — or draw pixel art text on it.

---

## Setup

```bash
pip install -r requirements.txt
```

Make sure you're authenticated with GitHub before pushing:

```bash
# Recommended
brew install gh && gh auth login

# Or embed a personal access token in the remote URL:
# https://YOUR_TOKEN@github.com/you/repo.git
```

---

## Commands

### `pattern` — draw text on your contribution graph

Draws pixel art text centered in the 52-week graph. Pattern days get many commits (dark green); background days get 1 commit (light green), so the text stands out clearly regardless of your other GitHub activity.

```bash
python3 main.py pattern \
  --repo ~/my-activity-repo \
  --remote https://github.com/YOU/REPO.git \
  --fresh \
  --push \
  --force-push
```

Default text is **NIKO❤️**. Use `--text` to change it.

| Flag | Default | Description |
|---|---|---|
| `--repo PATH` | `~/github-pattern` | Local path for the repo |
| `--remote URL` | — | GitHub remote URL |
| `--text TEXT` | `NIKO❤️` | Text to draw (supported letters: N I K O S H E R, space, ❤) |
| `--year INT` | last 52 weeks | Target calendar year |
| `--intensity N` | `30` | Commits per active pixel (10+ = darkest green) |
| `--bg-intensity N` | `1` | Commits per background day (creates uniform light canvas) |
| `--fresh` | off | Wipe existing history before drawing (use when redrawing) |
| `--push` | off | Push to remote when done |
| `--force-push` | off | Force-push (required when rewriting history) |

---

### `run` — fill a date range with random commits

Generates realistic commits across a date range with randomised timestamps and messages.

```bash
python3 main.py run \
  --repo ~/my-activity-repo \
  --remote https://github.com/<YOU>/<REPO>.git \
  --start 2025-03-18 \
  --end 2026-03-18 \
  --min 1 --max 6 \
  --push
```

| Flag | Default | Description |
|---|---|---|
| `--repo PATH` | `.` | Local path for the repo |
| `--remote URL` | — | GitHub remote URL |
| `--start YYYY-MM-DD` | 365 days ago | First day |
| `--end YYYY-MM-DD` | today | Last day |
| `--min N` | `1` | Minimum commits per day |
| `--max N` | `5` | Maximum commits per day |
| `--skip-weekends` | off | Skip Saturdays and Sundays |
| `--push` | off | Push to remote |
| `--force-push` | off | Force-push |

---

### `set-remote` — update the remote URL

```bash
python3 main.py set-remote \
  --repo ~/my-activity-repo \
  --remote https://github.com/YOU/NEW-REPO.git
```

---

## Tips

- Create an **empty** repo on GitHub first (no README, no .gitignore).
- Always use `--fresh --force-push` when redrawing the pattern.
- Use `--bg-intensity 0` if you want a gray background instead of light green.
- Enable **Private contributions** on your GitHub profile if the repo is private: Profile → Contribution settings → Private contributions.
