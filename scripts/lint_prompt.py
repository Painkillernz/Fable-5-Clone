#!/usr/bin/env python3
"""Lint the Fable 5 Clone drop-in prompt embedded in README.md.

Checks that the fenced prompt block is intact, within common system-prompt
size limits, and free of invisible characters that break when the prompt is
pasted into a chat UI. Optionally writes the extracted prompt to a file so
the behavioral eval runner can use it as the system prompt.

Exits non-zero with a list of problems if any check fails.
"""

import argparse
import pathlib
import re
import sys
import unicodedata

# Generous ceiling: most system-prompt fields accept far more, but a jump
# past this means something was pasted in that probably shouldn't be there.
MAX_CHARS = 10_000


def extract_prompt(readme_text: str) -> tuple[str, list[str]]:
    """Return (prompt, errors) for the single ```text block in the README."""
    errors = []
    blocks = re.findall(r"^```text\n(.*?)^```\s*$", readme_text, re.S | re.M)
    if len(blocks) != 1:
        errors.append(
            f"expected exactly one ```text fenced block in the README, found {len(blocks)}"
        )
        return "", errors

    prompt = blocks[0]
    if not prompt.strip():
        errors.append("the prompt block is empty")
    if len(prompt) > MAX_CHARS:
        errors.append(
            f"prompt is {len(prompt)} characters, over the {MAX_CHARS} limit"
        )
    if "```" in prompt:
        errors.append("nested triple-backtick fence inside the prompt block")

    for offset, ch in enumerate(prompt):
        if ch == "\n":
            continue
        # Cc = control characters, Cf = format characters (zero-width space,
        # BOM, direction marks) — all invisible and all break pasted prompts.
        if unicodedata.category(ch) in ("Cc", "Cf"):
            errors.append(
                f"invisible character U+{ord(ch):04X} at offset {offset}"
            )

    return prompt, errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readme", default="README.md", help="path to the README")
    parser.add_argument(
        "--extract-to",
        metavar="PATH",
        help="also write the extracted prompt to this file",
    )
    args = parser.parse_args()

    readme_text = pathlib.Path(args.readme).read_text(encoding="utf-8")
    prompt, errors = extract_prompt(readme_text)

    if errors:
        print("Prompt lint failed:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    if args.extract_to:
        out_path = pathlib.Path(args.extract_to)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(prompt, encoding="utf-8")
        print(f"Extracted prompt ({len(prompt)} chars) to {out_path}")
    else:
        print(f"Prompt lint passed ({len(prompt)} chars)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
