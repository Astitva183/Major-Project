"""Reconstruct a conservative proposed crosswalk from two pinned documentation files."""

from collections import Counter
from zipfile import ZipFile

from ml.prepare_dataset import sha256

DICTIONARY = "951b1cc865c53f38d935f41848718886a813667416ee4db9b623335c7df98fe3"
CROSSWALK = "85a651c612c965365e04cf837f830741d495976a20e1d7cd301fda966b82d858"
FEATURES = ("Math_SVI", "Spatial_SVI", "English_SVI", "Science_SVI", "ForLang_SVI", "Athletic_SVI")
ID = "RespondentID"
# Explicit deviations from the dictionary titles. No positional join.
ALIASES = {
    "AutomechanicInt": "Auto Mechanic",
    "ComputerDesignInt": "Computer Designer (Hardware)",
    "LabTechInt": "Laboratory Technologist or Technician",
}
EXCLUDE = {
    "AirplanepilotInt": "commercial or airline",
    "ArtistInt": "art medium unspecified",
    "BirthAttendInt": "midwife or support role",
    "ComedianInt": "actor proxy",
    "ComputerDesignInt": "hardware interpretation unconfirmed",
    "ComputerSciInt": "research specialization unconfirmed",
    "ConstructionWorkerInt": "trade unspecified",
    "DentalAssistInt": "link points to hygienists",
    "DoctorInt": "specialty unspecified",
    "EngineerInt": "discipline unspecified",
    "FinancialclerkInt": "bookkeeping proxy",
    "GardenerInt": "landscaping proxy",
    "InteriorDecoratorInt": "designer proxy",
    "LabTechInt": "clinical setting and level unspecified",
    "NurseInt": "registration unspecified",
    "PsychologistInt": "specialty unspecified",
    "RefrigSalesInt": "retail or wholesale",
    "SchoolTeacherInt": "grade unspecified",
    "SurgeonInt": "specialty unspecified",
    "TelephoneInstallInt": "line or equipment installation",
    "TruckDriverInt": "vehicle class unspecified",
    "SystemsAnalystInt": "computing domain unspecified",
}
SHARED = {
    "ArchitecturalEngInt": "17-2051.00",
    "NutritionistInt": "29-1031.00",
    "RancherInt": "11-9013.00",
}


def require(condition, message="Invalid SCIBS contract"):
    if not condition:
        raise ValueError(message)


def sheet(path, digest):
    from defusedxml.ElementTree import fromstring

    require(not path.is_symlink() and sha256(path.read_bytes()) == digest)
    with ZipFile(path) as book:
        strings = ["".join(t.itertext()) for t in fromstring(book.read("xl/sharedStrings.xml"))]
        for row in fromstring(book.read("xl/worksheets/sheet1.xml")).findall(".//{*}row"):
            result = {}
            for cell in row.findall("{*}c"):
                value = cell.findtext("{*}v")
                if value:
                    column = cell.get("r").rstrip("0123456789")
                    result[column] = strings[int(value)] if cell.get("t") == "s" else value
            if result:
                yield result


def audit(root, snapshot):
    (dictionary,) = root.glob("*/*SCIBS*.xlsx")
    (comparison,) = root.glob("*JSR*.xlsx")
    rows = list(sheet(dictionary, DICTIONARY))
    require(rows[2]["A"] == ID and tuple(r["A"] for r in rows[247:253]) == FEATURES)
    jobs = {r["A"].casefold(): r for r in list(sheet(comparison, CROSSWALK))[1:83]}
    catalogue = {t.occupation_id: t.title for t in snapshot.summaries}
    items = {}
    for row in rows[63:145]:
        field = row["A"]
        title = " ".join(row["C"].split()[:-1])
        job = jobs.pop(ALIASES.get(field, title).casefold())
        link = job.get("J", "")
        code = SHARED.get(field, link.split("/")[-1] if link.startswith("https://") else "")
        require(not code or code in catalogue)
        items[field] = dict(
            title=title,
            comparison=job["A"],
            source=link,
            code=code,
            current_title=catalogue.get(code),
            exclusion=EXCLUDE.get(field),
        )
    require(not jobs and len(items) == 82 and EXCLUDE.keys() <= items.keys())
    counts = Counter(item["code"] for item in items.values())
    for item in items.values():
        code = item["code"]
        if not code:
            item["exclusion"] = item["exclusion"] or "no single crosswalk code"
        elif counts[code] > 1:
            item["exclusion"] = "shared code"
    return dict(
        generation=snapshot.generation, dictionary=DICTIONARY, crosswalk=CROSSWALK, items=items
    )
