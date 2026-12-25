"""Hash the 36 established full-panel score vectors and stable permutations."""

import hashlib

import torch

from backend.app.services.context_rank import adjustment, coefficient
from evaluation.discipline_audit import CASES, GEN, bundle, features, profile

EXTRA = [
    ("Computer Science", "Programming|Systems Analysis", None),
    ("Software Engineering", "Git|PostgreSQL", "Develop software or computer applications."),
    (
        "AI and Data Science",
        "Python|Mathematics|Writing",
        "Analyze data to identify trends or relationships among variables.",
    ),
    (
        "Cybersecurity",
        "Wireshark|Troubleshooting",
        "Implement security measures for computer or information systems.",
    ),
    ("Electronics", "Repairing|Equipment Maintenance", "Computers and Electronics"),
    (
        "Electrical Engineering",
        "Troubleshooting|Technology Design",
        "Design electrical equipment or systems.",
    ),
    (
        "Mechanical Engineering",
        "AutoCAD|Equipment Selection",
        "Analyze design or requirements information for mechanical equipment or systems.",
    ),
    ("Civil Engineering", "AutoCAD|Critical Thinking", "Design structures or facilities."),
    ("Commerce and Finance", "Excel|Writing", "Analyze business or financial data."),
    ("Healthcare", "Service Orientation|Social Perceptiveness", "Medicine and Dentistry"),
    (
        "Agriculture",
        "Operations Monitoring|Quality Control Analysis",
        "Evaluate quality of plants or crops.",
    ),
    ("Arts and Design", "Writing|Photoshop", "Create images or other visual displays."),
    ("Humanities", "Reading Comprehension|Critical Thinking", "Conduct historical research."),
    (
        "Competing directions",
        "QuickBooks|Management of Financial Resources",
        "Design software applications.",
    ),
    (
        "Alias conflict",
        "SQL|!Structured query language SQL|Writing",
        "Design structures or facilities.",
    ),
    ("Project tool and academic subject", "Python|SQL", "Biology"),
]


def main():
    torch.set_num_threads(1)
    model, data, _ = bundle(GEN)
    report = bytearray()
    with torch.inference_mode():
        for i, (_, terms, label) in enumerate(CASES + EXTRA):
            p = profile(terms, label)
            ids = list(features(p, data["nodes"])[0])
            scores = model(torch.tensor([ids]))[0] + coefficient() * adjustment(
                [(c.role, c.key) for c in p.contexts], data["codes"]
            )
            if len(scores) != 920 or not scores.isfinite().all():
                raise ValueError("Invalid score panel")
            digest = hashlib.sha256(
                scores.numpy().tobytes()
                + scores.argsort(descending=True, stable=True).numpy().tobytes()
            ).hexdigest()
            report.extend(f"{i} {digest}\n".encode())
    result = hashlib.sha256(report).hexdigest()
    print(len(CASES + EXTRA), result)
    if result != "40d76b27c1b7ff6c8078d0439f5575620089fd2a528579f8141f951f7406f950":
        raise ValueError("Exact score/order mismatch with 8514cfe. Check numerical environment.")


if __name__ == "__main__":
    main()
