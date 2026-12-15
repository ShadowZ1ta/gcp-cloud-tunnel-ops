#!/usr/bin/env python3
"""Pre-publish privacy, compliance, and structural gate for gcp-cloud-tunnel-ops."""

from __future__ import annotations

import ipaddress
import json
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL_DIR = REPO_ROOT / "skills" / "gcp-cloud-tunnel-ops"
BLOCKLIST_FILE = REPO_ROOT / ".privacy-local-blocklist.txt"
SCAN_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".sh", ".ps1"}
SCAN_FILENAMES = {"LICENSE", ".gitignore"}

ALLOWLIST_PUBLIC_IPS = {
    "1.1.1.1",
    "8.8.8.8",
    "223.5.5.5",
    "119.29.29.29",
    "1.12.12.12",
}
NON_PUBLIC_RESERVED_NETS = (
    ipaddress.ip_network("100.64.0.0/10"),   # RFC 6598 Shared Address Space (CGNAT / Tailscale)
    ipaddress.ip_network("198.18.0.0/15"),   # RFC 2544 Benchmarking / Clash Fake-IP
)

GATE2_PERSONAL_PATTERNS = [
    ("personal_win_path", re.compile(r"\b[A-Za-z]:\\(?!(?:Windows|Program Files)\b)[^\s`'\">]+")),
    ("personal_mac_path", re.compile(r"/Users/(?!<)[^/\s`'\">]+")),
    ("desktop_hostname", re.compile(r"\bDESKTOP-[A-Z0-9]+\b")),
]

GATE3_GENERIC_PATTERNS = [
    ("specific_decimal_currency", re.compile(r"(?:HK|SG|AU|CA|NT)\$\s*\d+\.\d{2}\b|\b\d+hkd\b", re.I)),
    ("specific_calendar_date", re.compile(r"\b202\d-\d{2}-\d{2}\b")),
]

GATE4_COMPLIANCE_PATTERNS = [
    ("compliance_slang", re.compile(r"翻墙|科学上网|梯子|绕过审查|\bGFW\b", re.I)),
]


def load_local_blocklist() -> list[tuple[str, re.Pattern[str]]]:
    patterns: list[tuple[str, re.Pattern[str]]] = []
    if not BLOCKLIST_FILE.exists():
        return patterns
    for idx, raw in enumerate(BLOCKLIST_FILE.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append((f"local_blocklist_L{idx}", re.compile(line, re.I)))
    return patterns


def iter_repo_text_files() -> list[pathlib.Path]:
    self_path = pathlib.Path(__file__).resolve()
    blocklist_resolved = BLOCKLIST_FILE.resolve()
    files: list[pathlib.Path] = []
    for p in sorted(REPO_ROOT.rglob("*")):
        if not p.is_file():
            continue
        resolved = p.resolve()
        if resolved in (self_path, blocklist_resolved):
            continue
        if p.suffix.lower() in SCAN_SUFFIXES or p.name in SCAN_FILENAMES:
            files.append(p)
    return files


def is_allowed_ipv4(ip_str: str) -> bool:
    if ip_str in ALLOWLIST_PUBLIC_IPS:
        return True
    try:
        addr = ipaddress.ip_address(ip_str)
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv4Address) and any(addr in net for net in NON_PUBLIC_RESERVED_NETS):
        return True
    return addr.is_private or addr.is_loopback or addr.is_unspecified or addr.is_link_local or addr.is_multicast or (not addr.is_global)


def find_line_hits(files: list[pathlib.Path], patterns: list[tuple[str, re.Pattern[str]]]) -> list[str]:
    hits: list[str] = []
    for p in files:
        rel = p.relative_to(REPO_ROOT).as_posix()
        for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for label, pat in patterns:
                for m in pat.finditer(line):
                    hits.append(f"{rel}:{lineno} [{label}] -> {m.group(0)}")
    return hits


def check_gate1_secrets(files: list[pathlib.Path]) -> list[str]:
    secret_patterns = [
        ("uuid", re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")),
        (
            "key_material",
            re.compile(
                r"(?:public-key\s*:\s*[\"']?[A-Za-z0-9_-]{20,}|privateKey\s*:\s*[\"']?[A-Za-z0-9_-]{20,}|short-id\s*:\s*[\"']?[0-9a-fA-F]{8,}|PrivateKey\s*=\s*[A-Za-z0-9+/=]{20,})"
            ),
        ),
        ("billing_id", re.compile(r"\b[0-9A-F]{6}-[0-9A-F]{6}-[0-9A-F]{6}\b")),
    ]
    hits = find_line_hits(files, secret_patterns)
    bare_ip_pat = re.compile(r"(?<![.\d/])\b(?:\d{1,3}\.){3}\d{1,3}\b(?!/\d)")
    for p in files:
        rel = p.relative_to(REPO_ROOT).as_posix()
        for lineno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for m in bare_ip_pat.finditer(line):
                ip_val = m.group(0)
                if not is_allowed_ipv4(ip_val):
                    hits.append(f"{rel}:{lineno} [non_allowlist_ipv4] -> {ip_val}")
    return hits


def check_gate5_structure() -> tuple[list[str], dict[str, object]]:
    errors: list[str] = []
    skill_md = SKILL_DIR / "SKILL.md"
    if not skill_md.exists():
        return [f"Missing {skill_md}"], {}

    skill_text = skill_md.read_text(encoding="utf-8")
    if not (skill_text.startswith("---\n") and "name: gcp-cloud-tunnel-ops" in skill_text and "description:" in skill_text):
        errors.append("SKILL.md frontmatter missing required name/description")

    links = sorted(set(re.findall(r"\]\((\./[^)]+)\)", skill_text)))
    for link in links:
        if not (SKILL_DIR / link).exists():
            errors.append(f"Broken relative link in SKILL.md: {link}")

    json_checked = 0
    for md in sorted(SKILL_DIR.rglob("*.md")):
        rel = md.relative_to(REPO_ROOT).as_posix()
        text = md.read_text(encoding="utf-8")
        for idx, block in enumerate(re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S), 1):
            json_checked += 1
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                errors.append(f"{rel} json block #{idx} invalid: {exc}")

    md_stats = {
        md.relative_to(REPO_ROOT).as_posix(): len(md.read_text(encoding="utf-8").splitlines())
        for md in sorted(REPO_ROOT.rglob("*.md"))
    }
    return errors, {"links": links, "json_blocks": json_checked, "md_lines": md_stats}


def main() -> int:
    files = iter_repo_text_files()
    local_blocklist = load_local_blocklist()
    gate3_patterns = GATE3_GENERIC_PATTERNS + local_blocklist
    gates = [
        ("Gate 1 (Zero Secrets)", check_gate1_secrets(files)),
        ("Gate 2 (Zero Personal Paths/IDs)", find_line_hits(files, GATE2_PERSONAL_PATTERNS)),
        ("Gate 3 (Zero Personal Fingerprints)", find_line_hits(files, gate3_patterns)),
        ("Gate 4 (Zero Compliance Slang)", find_line_hits(files, GATE4_COMPLIANCE_PATTERNS)),
    ]
    struct_errors, struct_info = check_gate5_structure()
    gates.append(("Gate 5 (Structure, Links & JSON)", struct_errors))

    all_ok = True
    print(f"Scanned files: {len(files)} | local_blocklist_terms={len(local_blocklist)} | Struct: {struct_info}")
    for name, issues in gates:
        if issues:
            all_ok = False
            print(f"[FAIL] {name}: {len(issues)} issue(s)")
            for issue in issues:
                print(f"  - {issue}")
        else:
            print(f"[PASS] {name}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
