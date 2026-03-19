import random

COMMIT_MESSAGES = [
    # Feature work
    "add initial implementation",
    "implement core logic",
    "add feature scaffolding",
    "implement data processing layer",
    "add utility functions",
    "implement service layer",
    "add helper methods",
    "implement error handling",
    "add validation logic",
    "implement caching layer",
    "add configuration support",
    "implement retry mechanism",

    # Refactoring
    "refactor module structure",
    "clean up code style",
    "simplify logic",
    "extract reusable components",
    "rename variables for clarity",
    "improve code readability",
    "remove redundant code",
    "reorganize file structure",

    # Bug fixes
    "fix edge case handling",
    "fix off-by-one error",
    "fix null pointer issue",
    "fix type mismatch",
    "fix memory leak",
    "fix race condition",
    "fix incorrect calculation",
    "fix broken import",
    "fix formatting issue",
    "fix typo in variable name",

    # Tests
    "add unit tests",
    "add integration tests",
    "improve test coverage",
    "fix flaky test",
    "add test fixtures",
    "refactor test setup",

    # Docs & config
    "update documentation",
    "update README",
    "add inline comments",
    "update config defaults",
    "add example usage",
    "update dependencies",
    "bump version",
    "update changelog",

    # Minor tweaks
    "minor code cleanup",
    "minor style fixes",
    "minor performance improvement",
    "tweak logging output",
    "adjust timeout values",
    "update error messages",
    "improve variable naming",
    "optimize loop performance",
]


def random_message() -> str:
    return random.choice(COMMIT_MESSAGES)
