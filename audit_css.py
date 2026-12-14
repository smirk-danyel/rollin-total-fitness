from pathlib import Path
from collections import defaultdict
import re

css_file = Path("static/css/styles.css")

if not css_file.exists():
    print(f"CSS file not found: {css_file}")
    raise SystemExit(1)

css = css_file.read_text(encoding="utf-8-sig")

# Remove CSS comments while preserving line numbers
css = re.sub(
    r"/\*.*?\*/",
    lambda match: "\n" * match.group().count("\n"),
    css,
    flags=re.DOTALL
)

selectors = defaultdict(list)

# Find CSS selector blocks and their line numbers
for match in re.finditer(r"([^{}]+)\{", css):
    selector = " ".join(match.group(1).split())

    if not selector or selector.startswith("@"):
        continue

    line = css.count("\n", 0, match.start()) + 1
    selectors[selector].append(line)

duplicates = {
    selector: lines
    for selector, lines in selectors.items()
    if len(lines) > 1
}

report = []

report.append(f"CSS FILE: {css_file}")
report.append(f"TOTAL LINES: {len(css.splitlines())}")
report.append(f"TOTAL SELECTOR BLOCKS: {sum(map(len, selectors.values()))}")
report.append(f"DUPLICATED SELECTORS: {len(duplicates)}")
report.append(
    f"!important DECLARATIONS: {css.count('!important')}"
)
report.append("\nREPEATED SELECTORS AND LINE NUMBERS\n")

for selector, lines in sorted(
    duplicates.items(),
    key=lambda item: len(item[1]),
    reverse=True
):
    report.append(
        f"{selector}\n"
        f"Occurrences: {len(lines)} | Lines: {lines}\n"
    )

Path("css_audit_report.txt").write_text(
    "\n".join(report),
    encoding="utf-8"
)

print("\n".join(report[:65]))
print("\nFull report saved as css_audit_report.txt")