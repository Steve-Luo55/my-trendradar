"""Restore the whole application with a new fast-forward commit, preserving every revision."""
import argparse
from pathlib import Path
import re
import subprocess
import tempfile

REPOSITORY = "https://github.com/Steve-Luo55/my-trendradar.git"
TAG = "backup/pre-upgrade-20261222"
BASELINE = "0f4f1147e1890dab57663d4899c820b7b366f25a"


def restore(repository, revision=TAG, apply=False):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]*", revision) or ".." in revision:
        raise ValueError("Use an existing release tag or commit on master")
    with tempfile.TemporaryDirectory() as work:
        checkout = Path(work) / "restore"
        subprocess.run(["git", "clone", "-q", "--no-checkout", "--single-branch",
                        "--branch", "master", repository, str(checkout)], check=True)
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=checkout, text=True).strip()
        head = git("rev-parse", "origin/master")
        target = git("rev-parse", "--verify", revision + "^{commit}")
        if revision == TAG and target != BASELINE:
            raise RuntimeError("Backup tag no longer points to the verified baseline")
        git("merge-base", "--is-ancestor", target, head)
        tree = git("rev-parse", target + "^{tree}")
        print("当前", head, "目标", target, "目标文件树", tree)
        print(git("diff", "--shortstat", head, target))
        if tree == git("rev-parse", head + "^{tree}"):
            print("当前文件与目标完全一致，无需恢复。")
            return head
        commit = git("commit-tree", tree, "-p", head, "-m", "Restore application tree from " + target)
        git("diff", "--exit-code", "--quiet", target, commit)
        if apply:
            git("push", "origin", commit + ":refs/heads/master")
            print("已通过新提交恢复。请在 master 上运行 Get Hot News，保留发送邮件选项关闭。")
        else:
            print("已验证恢复提交与目标文件完全一致。本次仅演练，未推送。")
        return commit


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", default=TAG, help="A release tag or earlier master commit")
    parser.add_argument("--apply", action="store_true", help="Publish the verified restoration to master")
    args = parser.parse_args()
    restore(REPOSITORY, args.revision, args.apply)
