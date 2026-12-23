"""Bounded local parsing and section-based proposals. No uploads are written to disk."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from time import monotonic
from unicodedata import category, normalize

from backend.app.repositories.occupation_facts import label_key
from backend.app.services.skill_normalizer import map_skill


class InvalidDocument(Exception):
    pass


def parse(data, kind):
    import psutil

    worker = Path(__file__).with_name("resume_worker.py")
    # Isolated interpreter, no inherited credentials, no bytecode or diagnostic output.
    with subprocess.Popen(
        [sys.executable, "-IB", str(worker), kind],
        env={"SystemRoot": os.environ["SystemRoot"]} if sys.platform == "win32" else {},
        cwd=worker.parent,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as proc:
        try:
            monitor = psutil.Process(proc.pid)
            deadline = monotonic() + 8
            while True:
                try:
                    output, _ = proc.communicate(data, timeout=0.05)
                    break
                except subprocess.TimeoutExpired:
                    data = None
                    if monotonic() > deadline or monitor.memory_info().rss > 256 * 1024 * 1024:
                        raise InvalidDocument from None
            if proc.returncode == 3:
                raise ImportError
            if proc.returncode:
                raise InvalidDocument from None
            return json.loads(output)
        except (psutil.Error, ValueError, OSError):
            raise InvalidDocument from None
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


HEADINGS = {
    "skills": (
        "skills",
        "technical skills",
        "core skills",
        "soft skills",
        "key skills",
        "skills and abilities",
        "competencies",
        "professional skills",
    ),
    "qualifications": (
        "education",
        "education and training",
        "academic background",
        "qualifications",
        "educational qualifications",
        "academic qualifications",
        "educational background",
        "qualification",
    ),
    "projects": (
        "projects",
        "project",
        "academic projects",
        "personal projects",
        "selected projects",
    ),
    "certifications": (
        "certifications",
        "certificates",
        "certification",
        "licenses and certifications",
    ),
    "other": (
        "experience",
        "work experience",
        "professional experience",
        "contact",
        "references",
        "summary",
        "interests",
        "languages",
        "activities",
        "awards",
        "achievements",
        "internships",
        "hobbies",
        "objective",
        "profile",
        "personal details",
        "personal information",
        "contact information",
        "employment",
        "work history",
        "social links",
        "publications",
    ),
}
SECTIONS = {name: key for key, names in HEADINGS.items() for name in names}
CONTACT = re.compile(r"@|https?://|www\.|(?:\d[ ()+.-]*){8}|linkedin\.|github\.", re.I)
NEGATION = re.compile(r"\b(no|not|lack|lacking|without|learning to|not yet|never)\b", re.I)


def proposals(text, concepts):
    result = {key: [] for key in HEADINGS if key != "other"}
    seen = set()
    section = "other"
    labels = sorted({c.name for c in concepts}, key=len, reverse=True)
    label_keys = {label_key(label) for label in labels}
    pattern = (
        re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, labels)) + r")(?!\w)", re.I)
        if labels
        else None
    )
    attempts = 0
    for number, raw in enumerate(text.splitlines(), 1):
        line = " ".join(normalize("NFKC", raw).split()).strip("•·▪*- ")
        if not line or len(line) > 500 or any(category(ch).startswith("C") for ch in line):
            continue
        heading, colon, rest = line.partition(":")
        key = heading.strip().casefold().replace("&", "and")
        if key in SECTIONS:
            section = SECTIONS[key]
            line = rest.strip()
        elif colon and section == "skills":
            # Check the whole statement before discarding a category prefix.
            if NEGATION.search(line) or CONTACT.search(line):
                continue
            # In "Writing: beginner" retain the skill, never infer proficiency.
            line = (
                f"{heading.strip()}, {rest.strip()}"
                if label_key(heading) in label_keys
                else rest.strip()
            )
        if not line or CONTACT.search(line):
            continue
        if section in ("qualifications", "projects", "certifications") and len(line) <= 120:
            identity = (section, line.casefold())
            if identity not in seen and len(result[section]) < 15:
                result[section].append({"text": line, "line": number})
                seen.add(identity)
        if NEGATION.search(line) or len(result["skills"]) >= 50:
            continue
        # Fuzzy matching is restricted to short entries in explicit skills lists.
        terms = re.split(r"[,;|•·/]", line) if section == "skills" else []
        if pattern and section in ("skills", "projects", "certifications"):
            terms.extend(m.group() for m in pattern.finditer(line))
        for term in terms:
            term = term.strip(" .-")
            identity = ("skills", term.casefold())
            if not 2 <= len(term) <= 120 or identity in seen:
                continue
            if attempts >= 150 or len(result["skills"]) >= 50:
                break
            attempts += 1
            seen.add(identity)
            mapping = map_skill(term, concepts)
            if mapping.candidates:
                result["skills"].append({"line": number, "mapping": mapping})
    return result
