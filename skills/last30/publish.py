import json
import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path

from research import EVIDENCE, ROOT

MAX_REPORT_BYTES = 96_000
HISTORY_SECTIONS = ("Narativy", "Mapa sentimentu", "Otevřené otázky")


def sanitize(markdown):
    markdown = "".join(
        char for char in markdown
        if char in "\n\t" or unicodedata.category(char) not in {"Cc", "Cf", "Cs"}
    )
    markdown = re.sub(r"!\[[^\]\n]*\](?:\([^\n]*?\)|\[[^\]\n]*\])", "", markdown)
    markdown = re.sub(r"(?m)^[ \t]*::[^\n]*\n?", "", markdown)
    markdown = markdown.replace("![", "[").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"(?m)^( {0,3})&gt; ", r"\1> ", markdown).strip()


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


def update_snapshot(snapshot, evidence, report):
    rows = [row for row in evidence.get("evidence", [])
            if isinstance(row, dict) and row.get("date") and row.get("text")
            and row["text"] != "[úryvek vyřazen bezpečnostním filtrem]"]
    coverage = {row["source"].split(" (", 1)[0] for row in rows}
    if len(rows) < 5 or len(coverage) < 2:
        return
    sections = dict(re.findall(r"(?ms)^## ([^\n]+)\n(.*?)(?=^## |\Z)", report))
    if not all(sections.get(name, "").strip() for name in HISTORY_SECTIONS[:2]):
        return
    if snapshot.parent.resolve() != snapshot.parent or snapshot.is_symlink():
        raise ValueError("Unsafe snapshot path")
    if snapshot.exists():
        with snapshot.open(encoding="utf-8") as file:
            previous = file.read(MAX_REPORT_BYTES)
        metadata = previous.split("\n---\n", 1)[0] if previous.startswith("---\n") else ""
        stamp = re.search(r"(?m)^timestamp: (\d{4}-\d{2}-\d{2})T", metadata)
        if stamp and stamp[1] > evidence["end"]:
            return
        previous_coverage = re.search(r"(?m)^coverage: (\[[^\n]*\])$", metadata)
        if previous_coverage:
            try:
                previous_sources = json.loads(previous_coverage[1])
            except json.JSONDecodeError:
                return
            previous_core = {name for name in previous_sources if isinstance(name, str)} & {"Reddit", "Hacker News", "X"}
            if previous_core - coverage:
                return
    summary = "\n\n".join(f"## {name}\n\n{sections[name].strip()}"
                          for name in HISTORY_SECTIONS if sections.get(name, "").strip())
    start = evidence.get("start", "")
    if not isinstance(start, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", start):
        start = evidence["end"]
    atomic_write(snapshot, f"---\ntitle: {json.dumps(evidence['topic'], ensure_ascii=False)}\n"
                 f"timestamp: {evidence['end']}T00:00:00Z\nstart: {start}\n"
                 f"coverage: {json.dumps(sorted(coverage), ensure_ascii=False)}\n---\n\n{summary}\n")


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
    update_snapshot(root / "memory" / "topics" / f"last30-{slug}.md", evidence, report)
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
