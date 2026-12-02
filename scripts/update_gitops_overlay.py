import argparse
import re
import subprocess
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Update and push a GitOps image tag.")
    parser.add_argument("--environment", choices=("dev", "qa"), required=True)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()

    if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", args.tag) is None:
        parser.error("tag must be a valid Docker image tag")

    kustomization = Path("overlays") / args.environment / "kustomization.yaml"
    lines = kustomization.read_text(encoding="utf-8").splitlines(keepends=True)
    tag_lines = [index for index, line in enumerate(lines) if line.lstrip().startswith("newTag:")]
    if len(tag_lines) != 1:
        raise SystemExit(f"Expected one image newTag in {kustomization}, found {len(tag_lines)}")

    index = tag_lines[0]
    indentation = lines[index][:len(lines[index]) - len(lines[index].lstrip())]
    lines[index] = f"{indentation}newTag: {args.tag}\n"
    kustomization.write_text("".join(lines), encoding="utf-8")

    subprocess.run(["git", "diff", "--check"], check=True)
    diff = subprocess.run(["git", "diff", "--quiet", "--", str(kustomization)], check=False)
    if diff.returncode == 0:
        print(f"{args.environment.capitalize()} already uses {args.tag}; no GitOps commit is needed.")
        return 0
    if diff.returncode != 1:
        raise subprocess.CalledProcessError(diff.returncode, diff.args)

    subprocess.run(["git", "config", "user.name", "github-actions[bot]"], check=True)
    subprocess.run(
        ["git", "config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
        check=True,
    )
    subprocess.run(["git", "add", "--", str(kustomization)], check=True)
    commit_subject = (
        f"Deploy {args.tag} to dev" if args.environment == "dev" else f"Promote {args.tag} to QA"
    )
    subprocess.run(["git", "commit", "-m", commit_subject], check=True)
    subprocess.run(["git", "push", "origin", "main"], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
