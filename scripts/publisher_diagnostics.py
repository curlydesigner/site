"""Summarize the pinned publisher's failure without logging secrets or URLs."""
import re
import sys
from pathlib import Path


def summarize(receipt):
    # Never echo arbitrary receipt lines (some include signed URLs and tokens).
    stages = [
        ("finalizing...", "finalize"),
        ("uploading ", "file upload"),
        ("creating publish (", "create/update request"),
    ]
    stage = next((name for prefix, name in stages if prefix in receipt), "manifest preparation")
    print("Publisher failure stage:", stage)
    if "Argument list too long" in receipt:
        print("Publisher exceeded the operating system argument-size limit.")
    for label, pattern in [
        ("HTTP status", r"HTTP ([45]\d\d)\b"),
        ("Failed file count", r"(\d+) file\(s\) failed to upload"),
        ("Curl exit code", r"curl: \((\d+)\)"),
    ]:
        matches = sorted(set(re.findall(pattern, receipt)))
        if matches:
            print(label + ":", ", ".join(matches))
    lower = receipt.lower()
    for token, label in [
        ("quota", "Account or site quota reported"),
        ("too large", "Size limit reported"),
        ("too many files", "File count limit reported"),
        ("storage limit", "Storage limit reported"),
        ("invalid content type", "Unsupported content type reported"),
        ("unauthorized", "Authorization failure reported"),
    ]:
        if token in lower:
            print(label)


if __name__ == "__main__":
    summarize(Path(sys.argv[1]).read_text(errors="replace"))
