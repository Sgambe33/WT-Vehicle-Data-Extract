import json
import os
import subprocess
import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

DATAMINE_LOCATION = os.getenv("DATAMINE_LOCATION", "E:\\War-Thunder-Datamine")


def read_updates(file_path):
    """Read the updates.json file and return the list of (commit SHA, date string) tuples sorted chronologically."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            updates = json.load(f)
        commits = [
            (update["commithash"], update["date"])
            for update in updates
            if "commithash" in update and "date" in update
        ]
        commits.sort(key=lambda x: datetime.strptime(x[1], "%d-%m-%Y"))
        return commits
    except FileNotFoundError:
        print(f"File not found: {file_path}")
        return []
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON: {e}")
        return []


def checkout_commit(commit_sha):
    """Checkout a specific commit using Git."""
    sha = commit_sha[0] if isinstance(commit_sha, (tuple, list)) else commit_sha
    try:
        # In a shallow clone, fetch only that commit; a plain fetch would download its whole history
        is_shallow = subprocess.run(
            ["git", "rev-parse", "--is-shallow-repository"],
            capture_output=True, text=True, cwd=DATAMINE_LOCATION
        ).stdout.strip() == "true"
        subprocess.run(
            ["git", "fetch", *(["--depth=1"] if is_shallow else []), "origin", sha],
            check=True,
            text=True,
            cwd=DATAMINE_LOCATION
        )
        subprocess.run(
            ["git", "checkout", sha, "--force"],
            check=True,
            text=True,
            cwd=DATAMINE_LOCATION
        )
        print(f"Checked out commit: {sha}")
    except subprocess.CalledProcessError as e:
        print(f"Error checking out commit {sha}: {e}")


def run_main(extra_args=()):
    """Run main.py using Python."""
    try:
        subprocess.run([sys.executable, "main.py", *extra_args], check=True, text=True)
        print("main.py executed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Error running main.py: {e}")

def main():
    updates_file = "./utils/updates.json"
    commits = read_updates(updates_file)

    if not commits:
        print("No commits found in updates.json.")
        return

    start_date_str = "11-06-2023"
    start_date = datetime.strptime(start_date_str, "%d-%m-%Y")

    filtered_commits = [
        commit for commit in commits
        if datetime.strptime(commit[1], "%d-%m-%Y") > start_date
    ]

    if not filtered_commits:
        print(f"No commits found after {start_date_str}.")
        return

    for i, commit_sha in enumerate(filtered_commits):
        checkout_commit(commit_sha)
        is_last = i == len(filtered_commits) - 1
        run_main()

if __name__ == "__main__":
    main()
