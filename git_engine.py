
import os
import re
import json
import shutil
import tempfile
import subprocess

from contextlib import contextmanager
from datetime import date
from pathlib import Path

from PySide6.QtCore import QThread, Signal


class GitEngine:

    MARKER = ".gitcanvas.json"

    def __init__(self, log=None, progress=None):
        self.log = log or (lambda message: None)
        self.progress = progress or (lambda value: None)

    def run(self, args, cwd=None, env=None):
        process_env = os.environ.copy()

        process_env["GH_HOST"] = "github.com"
        process_env["GH_PROMPT_DISABLED"] = "1"
        process_env["GIT_TERMINAL_PROMPT"] = "0"

        if env:
            process_env.update(env)

        result = subprocess.run(
            args,
            cwd=cwd,
            env=process_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
            creationflags=getattr(
                subprocess,
                "CREATE_NO_WINDOW",
                0
            )
        )

        if result.returncode != 0:
            raise RuntimeError(
                result.stderr.strip()
                or result.stdout.strip()
                or "Command failed."
            )

        return result.stdout.strip()

    def check_dependencies(self):
        for command in ("git", "gh"):
            if not shutil.which(command):
                raise RuntimeError(
                    f"{command} is not installed."
                )

    def identity(self):
        self.check_dependencies()

        user = json.loads(
            self.run(["gh", "api", "user"])
        )

        username = user["login"]
        user_id = user["id"]

        return {
            "username": username,
            "email": (
                f"{user_id}+{username}"
                "@users.noreply.github.com"
            )
        }

    def validate_name(self, name):
        if not re.fullmatch(
            r"[a-zA-Z0-9._-]{1,100}", name
        ):
            raise ValueError(
                "Invalid repository name."
            )

        if name.lower() in (
            ".", "..", "gitcanvas", ".github"
        ):
            raise ValueError(
                "Repository name is reserved."
            )

    def validate_email(self, email):
        if not re.fullmatch(
            r"[^\s@<>]+@[^\s@<>]+", email
        ):
            raise ValueError("Invalid email address.")

    def configure_git(self, folder, username, email):

        self.run([
            "git", "config",
            "user.name", username
        ], cwd=folder)

        self.run([
            "git", "config",
            "user.email", email
        ], cwd=folder)

    def commit(self, folder, message, timestamp=None):

        env = {}

        if timestamp:
            env["GIT_AUTHOR_DATE"] = timestamp
            env["GIT_COMMITTER_DATE"] = timestamp

        self.run([
            "git", "commit",
            "--no-gpg-sign",
            "-m", message
        ], cwd=folder, env=env)

    def push(self, folder, branch):

        self.run([
            "git", "push",
            "origin",
            f"HEAD:refs/heads/{branch}"
        ], cwd=folder)

    @contextmanager
    def workspace(
        self,
        repo,
        expected_username,
        email,
        allow_create=True
    ):

        self.validate_name(repo)
        self.validate_email(email)

        account = self.identity()
        username = account["username"]

        if username != expected_username:
            raise RuntimeError(
                "GitHub account changed. Refresh first."
            )

        full_name = f"{username}/{repo}"

        repositories = self.run([
            "gh", "api",
            "user/repos?affiliation=owner&per_page=100",
            "--paginate",
            "--jq", ".[].full_name"
        ])

        existing = {
            item.lower()
            for item in repositories.splitlines()
        }

        created = full_name.lower() not in existing

        if created:

            if not allow_create:
                raise RuntimeError(
                    "Target repository does not exist."
                )

            self.log(
                f"Creating private repository: {full_name}"
            )

            self.run([
                "gh", "repo", "create",
                full_name,
                "--private",
                "--add-readme",
                "--description",
                "GitCanvas generated contribution art."
            ])

        info = json.loads(self.run([
            "gh", "repo", "view", full_name,
            "--json",
            "nameWithOwner,isPrivate,isFork,"
            "isArchived,defaultBranchRef,url"
        ]))

        if (
            not info["isPrivate"]
            or info["isFork"]
            or info["isArchived"]
            or info["nameWithOwner"].lower()
            != full_name.lower()
        ):
            raise RuntimeError(
                "Repository is not an eligible private sandbox."
            )

        branch_info = info["defaultBranchRef"]

        if not branch_info:
            raise RuntimeError(
                "Repository has no default branch."
            )

        branch = branch_info["name"]

        with tempfile.TemporaryDirectory(
            prefix="gitcanvas_"
        ) as temp:

            folder = Path(temp) / "repository"

            self.log("Cloning repository...")

            self.run([
                "gh", "repo", "clone",
                full_name, str(folder)
            ])

            marker = folder / self.MARKER

            self.configure_git(
                folder,
                "GitCanvas",
                "gitcanvas@example.invalid"
            )

            if created:

                marker.write_text(
                    json.dumps({
                        "application": "GitCanvas",
                        "version": 1,
                        "owner": username,
                        "purpose": "Generated contribution art"
                    }, indent=2),
                    encoding="utf-8"
                )

                self.run([
                    "git", "add", self.MARKER
                ], cwd=folder)

                self.commit(
                    folder,
                    "Initialize GitCanvas sandbox"
                )

                self.push(folder, branch)

            else:

                if marker.is_symlink() or not marker.is_file():
                    raise RuntimeError(
                        "Existing repository is not a "
                        "GitCanvas sandbox. Choose another name."
                    )

                metadata = json.loads(
                    marker.read_text(encoding="utf-8")
                )

                if (
                    metadata.get("application") != "GitCanvas"
                    or metadata.get("owner") != username
                ):
                    raise RuntimeError(
                        "Invalid GitCanvas workspace."
                    )

            self.configure_git(
                folder, username, email
            )

            self.log("Workspace validated.")

            yield folder, branch, info

    def generate(
        self,
        repo,
        username,
        email,
        preview_data
    ):

        if not preview_data:
            raise ValueError("Generate a preview first.")

        for day, count in preview_data.items():

            if day > date.today():
                raise ValueError(
                    "Future dates are not supported."
                )

            if not 1 <= count <= 50:
                raise ValueError(
                    "Invalid daily commit count."
                )

        total = sum(preview_data.values())

        if not 1 <= total <= 20000:
            raise ValueError(
                "Invalid total commit count."
            )

        self.progress(0)

        with self.workspace(
            repo, username, email
        ) as (folder, branch, info):

            self.progress(10)

            activity = folder / "activity"

            if activity.is_symlink():
                raise RuntimeError(
                    "Invalid activity directory."
                )

            activity.mkdir(exist_ok=True)

            processed = 0
            created = 0
            skipped = 0

            for day, target in sorted(
                preview_data.items()
            ):

                day_string = day.isoformat()

                relative_path = (
                    f"activity/{day_string}.txt"
                )

                path = folder / relative_path

                if path.is_symlink():
                    raise RuntimeError(
                        "Invalid activity file."
                    )

                existing = 0

                if path.exists():
                    existing = len(
                        path.read_text(
                            encoding="utf-8"
                        ).splitlines()
                    )

                remaining = max(
                    0, target - existing
                )

                skipped += min(existing, target)

                for index in range(
                    existing + 1,
                    existing + remaining + 1
                ):

                    with path.open(
                        "a",
                        encoding="utf-8"
                    ) as file:

                        file.write(
                            f"Generated activity art "
                            f"{day_string} #{index}\n"
                        )

                    self.run([
                        "git", "add",
                        "--", relative_path
                    ], cwd=folder)

                    timestamp = (
                        f"{day_string}T12:00:00+00:00"
                    )

                    self.commit(
                        folder,
                        f"GitCanvas art: "
                        f"{day_string} #{index}",
                        timestamp
                    )

                    created += 1

                    self.progress(
                        10 + int(
                            (processed + index - existing)
                            / total * 80
                        )
                    )

                processed += target

                self.progress(
                    10 + int(processed / total * 80)
                )

                self.log(
                    f"{day_string}: "
                    f"{remaining} created, "
                    f"{min(existing, target)} existing"
                )

            self.progress(95)

            if created:

                self.log("Pushing commits...")

                self.push(folder, branch)

            else:

                self.log(
                    "Nothing to push. "
                    "All target counts already satisfied."
                )

            self.progress(100)

            return {
                "repository": info["nameWithOwner"],
                "url": info["url"],
                "commits": created,
                "skipped": skipped,
                "days": len(preview_data)
            }


class TaskWorker(QThread):

    log_message = Signal(str)
    progress_changed = Signal(int)
    completed = Signal(dict)
    failed = Signal(str)

    def __init__(self, task, parent=None):

        super().__init__(parent)

        self.task = task

    def run(self):

        try:

            result = self.task(
                self.log_message.emit,
                self.progress_changed.emit
            )

            self.completed.emit(result)

        except Exception as error:

            self.failed.emit(str(error))
