import json
import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path

from research import EVIDENCE, ROOT

MAX_REPORT_BYTES = 96_000


def sanitize(markdown):
    markdown = "".join(
        char for char in markdown
        if char in "\n\t" or unicodedata.category(char) not in {"Cc", "Cf", "Cs"}
    )
    markdown = re.sub(r"!\[[^\]\n]*\](?:\([^\n]*?\)|\[[^\]\n]*\])", "", markdown)
    markdown = re.sub(r"(?m)^[ \t]*::[^\n]*\n?", "", markdown)
    return markdown.replace("![", "[").replace("<", "&lt;").replace(">", "&gt;").strip()


def atomic_write(path, text):
    if path.parent.resolve() != path.parent or path.is_symlink():
        raise ValueError("Unsafe report path")
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=path.parent, prefix=".last30-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(text)
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def publish(evidence, markdown, dispatch_id="", root=ROOT):
    if "error" in evidence:
        return None
    slug, end = evidence["slug"], evidence["end"]
    if not re.fullmatch(r"[a-z0-9-]{1,160}", slug) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", end):
        raise ValueError("Invalid report identity")
    if not isinstance(markdown, str) or not markdown.strip() or len(markdown.encode("utf-8")) > MAX_REPORT_BYTES:
        raise ValueError("Missing or oversized Last30 report")
    report = sanitize(markdown)
    if not report:
        raise ValueError("Empty sanitized Last30 report")
    if re.fullmatch(r"chain-[a-f0-9]{32}", dispatch_id):
        report += f"\n\nIdentifikátor řetězce: `{dispatch_id}`"
    api = evidence["api"]
    report += (
        "\n\n## Evidence spotřeby X\n\n"
        f"- Poskytovatel: {api['provider']}\n"
        f"- Pokusy: {api['requests']}. Úspěšné stránky: {api['pages']}. Stažené položky: {api['postsFetched']}.\n"
        f"- Rezervováno v tomto běhu: {api['reservedMicroUsd'] / 1_000_000:.6f} USD.\n"
        f"- Orientační cena úspěšných odpovědí: {api['estimatedMicroUsd'] / 1_000_000:.6f} USD.\n"
    )
    target = Path("output") / "articles" / f"last30-{slug}-{end}.md"
    atomic_write(root / target, report)
    if evidence.get("evidence"):
        snapshot = root / "memory" / "topics" / f"last30-{slug}.md"
        atomic_write(snapshot, f"---\ntitle: {json.dumps(evidence['topic'], ensure_ascii=False)}\n"
                               f"timestamp: {end}T00:00:00Z\n---\n\n{report}")
    return target


if __name__ == "__main__":
    payload = sys.stdin.buffer.read(1_000_001)
    if len(payload) > 1_000_000:
        raise SystemExit("Last30 payload exceeds the size limit")
    if sys.argv[1:] == ["--local"]:
        data = json.loads(payload)
        target = publish(data["evidence"], data["report"])
    else:
        data = json.loads(EVIDENCE.read_bytes())
        target = publish(data, payload.decode("utf-8"), os.environ.get("LAST30_DISPATCH_ID", ""))
    if target:
        print(target.as_posix())
