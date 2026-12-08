"""Run the overview-review skill against the current branch and print the review.

Prints the review to stdout only when the overview skill needs attention. When
the branch changes no skill other than pulumi-overview, it prints nothing. When
the review finds that no change is needed, it prints the review to stderr.

    uv run python scripts/review_overview.py [base-ref]
"""

import subprocess
import sys
from pathlib import Path

import anthropic
import frontmatter

ROOT = Path(__file__).resolve().parent.parent
OVERVIEW = "pulumi/skills/pulumi-overview/SKILL.md"
REVIEW_SKILL = ROOT / ".claude/skills/overview-review/SKILL.md"
# Files inside <plugin group>/skills/<skill>/. Skills under .claude/ do not ship.
SKILL_PATHS = (":(glob)*/skills/*/**", ":(exclude).claude")
NO_CHANGE = "**Overview skill:** No change needed"
MODEL = "claude-sonnet-4-6"  # Keep in step with SONNET_MODEL in tests/llm_client.py.


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def show(ref: str, path: str) -> str | None:
    result = subprocess.run(["git", "show", f"{ref}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def tag(name: str, text: str | None) -> str:
    return f"<{name}>\n{text.strip()}\n</{name}>" if text else ""


def main() -> None:
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    merge_base = git("merge-base", base, "HEAD").strip()
    changed = git("diff", "--name-only", "--no-renames", merge_base, "HEAD", "--", *SKILL_PATHS).splitlines()
    skill_dirs = sorted({"/".join(path.split("/")[:3]) for path in changed} - {str(Path(OVERVIEW).parent)})
    if not skill_dirs:
        return

    parts = [
        tag("overview_on_base_branch", show(merge_base, OVERVIEW)),
        tag("overview_diff", git("diff", merge_base, "HEAD", "--", OVERVIEW) or "None."),
    ]
    for skill_dir in skill_dirs:
        skill_md, use_cases = f"{skill_dir}/SKILL.md", f"{skill_dir}/use_cases.yaml"
        before, after = show(merge_base, skill_md), show("HEAD", skill_md)
        status = "added" if before is None else "deleted" if after is None else "updated"
        files = [path for path in changed if path.startswith(skill_dir + "/")]
        sections = [tag("changed_files", "\n".join(files))]
        if status == "updated":
            sections.append(tag("skill_md_diff", git("diff", merge_base, "HEAD", "--", skill_md) or "None."))
            sections.append(tag("use_cases_diff", git("diff", merge_base, "HEAD", "--", use_cases)))
        sections.append(tag("skill_md", after or before))
        sections.append(tag("use_cases", show("HEAD", use_cases) or show(merge_base, use_cases)))
        body = "\n".join(section for section in sections if section)
        parts.append(f'<skill path="{skill_dir}" status="{status}">\n{body}\n</skill>')

    response = anthropic.Anthropic().messages.create(
        model=MODEL,
        max_tokens=4096,
        temperature=0,
        system=frontmatter.load(REVIEW_SKILL).content,
        messages=[{"role": "user", "content": "\n\n".join(parts)}],
    )
    review = "".join(block.text for block in response.content if block.type == "text")
    print(review, file=sys.stderr if NO_CHANGE in review else sys.stdout)


if __name__ == "__main__":
    main()
