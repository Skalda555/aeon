import json
import os
import re
import sys
import tempfile
import unicodedata
from collections import Counter
from pathlib import Path

from research import DEFAULT_DAYS, EVIDENCE, ROOT, display_title, report_stem

MAX_REPORT_BYTES = 96_000
HISTORY_SECTIONS = ("Narativy", "Mapa sentimentu", "Otevřené otázky")
LINK = re.compile(r"\[([^\[\]\n]+)\]\((https://[^\s()<>]+)\)")
DISCUSSION_LABEL = re.compile(r"(HN|Hacker News|Reddit)\s*:\s*(titulek|komentář)", re.I)
SOURCES_HEADING = "## Zdroje a spotřeba API"
WEB_LABEL = "**Doplněné výsledky WebSearch:**"


def sanitize(markdown):
    markdown = "".join(
        char for char in markdown
        if char in "\n\t" or unicodedata.category(char) not in {"Cc", "Cf", "Cs"}
    )
    markdown = re.sub(r"!\[[^\]\n]*\](?:\([^\n]*?\)|\[[^\]\n]*\])", "", markdown)
    markdown = re.sub(r"(?m)^[ \t]*::[^\n]*\n?", "", markdown)
    markdown = markdown.replace("![", "[").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"(?m)^( {0,3})&gt; ", r"\1> ", markdown).strip()


def report_sources(report, rows, statuses):
    rows_by_url = {row["url"].rstrip("/"): row for row in rows
                   if isinstance(row, dict) and isinstance(row.get("url"), str) and row.get("source")}
    headline_urls = {row["headline_url"].rstrip("/") for row in rows_by_url.values()
                     if row.get("headline_url")}

    def discussion_citation(match):
        label, url = match.groups()
        kind = DISCUSSION_LABEL.fullmatch(label)
        if not kind:
            return match[0]
        row = rows_by_url.get(url.rstrip("/"), {})
        if kind[2].lower() == "titulek" and row.get("kind") == "komentář":
            parent = row.get("headline_url")
            return f"[{label}]({parent})" if parent else "(odkaz na titulek v podkladech chybí)"
        if kind[2].lower() == "komentář" and (
            row.get("kind") == "vlákno" or url.rstrip("/") in headline_urls
        ):
            return "(odkaz na komentář v podkladech chybí)"
        return match[0]

    report = LINK.sub(discussion_citation, report)
    if SOURCES_HEADING not in report.splitlines():
        return report

    report = re.sub(r"(?m)^(Období:[^\n]*?)\s*·\s*Použito [^.\n]+\.[ \t]*", r"\1. ", report)
    report = re.sub(r"(?m)^(?:- )?\*\*(?:Vzorek evidence|Evidence kolektoru):\*\*[^\n]*\n?", "", report)
    body, footer = re.split(r"(?m)^" + re.escape(SOURCES_HEADING) + r"$", report, maxsplit=1)
    cited = {url.rstrip("/") for _, url in LINK.findall(body)}
    web_links = {}
    source_lines = []
    for line in footer.splitlines():
        if line.startswith(WEB_LABEL):
            for match in LINK.finditer(line):
                url = match[2].rstrip("/")
                if url in cited and url not in rows_by_url and url not in headline_urls:
                    web_links.setdefault(url, match[0])
        else:
            source_lines.append(line)
    platforms = {row["source"].split(" (", 1)[0] for row in rows_by_url.values()}
    counts = Counter("Hacker News (komentáře)" if row["source"] == "Hacker News" and row.get("kind") == "komentář"
                     else row["source"] for row in rows_by_url.values())
    counts_text = ", ".join(f"{source} {count}" for source, count in sorted(counts.items()))
    collector = (f"**Evidence kolektoru:** Počet položek je {len(rows_by_url)} "
                 f"a počet platforem {len(platforms)}.")
    if counts_text:
        collector += f" {counts_text}."
    availability = " · ".join(f"{name} ({info['stav']})" for name, info in statuses.items())
    if availability:
        collector += f"\n\n**Dostupnost kolektoru.** {availability}."
    web = f"{WEB_LABEL} {len(web_links)}."
    if web_links:
        web += " " + " · ".join(web_links.values())
    remaining = "\n".join(source_lines).strip()
    return "\n\n".join(part for part in (body.rstrip(), SOURCES_HEADING, collector, web, remaining) if part)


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


def update_snapshot(snapshot, evidence, report, title):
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
    atomic_write(snapshot, f"---\ntitle: {json.dumps(title, ensure_ascii=False)}\n"
                 f"timestamp: {evidence['end']}T00:00:00Z\nstart: {start}\n"
                 f"coverage: {json.dumps(sorted(coverage), ensure_ascii=False)}\n---\n\n{summary}\n")


def publish(evidence, markdown, dispatch_id="", root=ROOT):
    if "error" in evidence:
        return None
    days = evidence.get("days", DEFAULT_DAYS)
    stem = report_stem(evidence["slug"], days)
    end = evidence["end"]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", end):
        raise ValueError("Invalid report identity")
    if not isinstance(markdown, str) or not markdown.strip() or len(markdown.encode("utf-8")) > MAX_REPORT_BYTES:
        raise ValueError("Missing or oversized Last30 report")
    report = report_sources(sanitize(markdown), evidence.get("evidence", []), evidence.get("sources", {}))
    if not report:
        raise ValueError("Empty sanitized Last30 report")
    title = display_title(evidence["topic"], days)
    body = re.sub(r"\A# [^\n]*(?:\n+|$)", "", report, count=1)
    report = f"# {sanitize(title)}\n\n{body}".rstrip()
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
    target = Path("output") / "articles" / f"{stem}-{end}.md"
    atomic_write(root / target, report)
    update_snapshot(root / "memory" / "topics" / f"{stem}.md", evidence, report, title)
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
