"""Only explicit software names or reviewed abbreviations. Never fuzzy-select software."""

from collections import defaultdict
from functools import lru_cache

from backend.app.repositories.catalogue import SkillConcept
from backend.app.repositories.occupation_facts import label_key
from backend.app.services.ranking.graph import _graph_index
from backend.app.services.skill_normalizer import map_skill

ALIASES = {
    "sql": "Structured query language SQL",
    "css": "Cascading style sheets CSS",
    "html": "Hypertext markup language HTML",
    "excel": "Microsoft Excel",
}


def key(text):
    name = label_key(text)
    return label_key(ALIASES.get(name, name))


def identifier(node):
    return (
        "sw:" + node["element_id"] + ":" + node["uid"].split(":")[-1]
        if node["kind"] == "Software"
        else node["element_id"]
    )


@lru_cache(maxsize=1)
def software(repository, generation):
    graph = _graph_index(repository, generation)
    by_name = defaultdict(list)
    for uid in sorted(graph.incoming):
        n = graph.nodes[uid]
        if n["kind"] == "Software" and len(n["name"]) <= 120:
            by_name[label_key(n["name"])].append(
                SkillConcept(
                    element_id=identifier(n), name=n["name"], description=n.get("category")
                )
            )
    return dict(by_name)


def software_match(term, lookup):
    items = lookup.get(key(term))
    if items:
        match = map_skill(items[0].name, items)
        return match.model_copy(update={"input": term})
    if label_key(term) == "java":
        choices = lookup.get("oracle java", []) + lookup.get("sun microsystems java", [])
        if choices:
            from backend.app.schemas.skills import SkillMapping

            return SkillMapping(
                input=term,
                status="ambiguous",
                candidates=[map_skill(c.name, [c]).candidates[0] for c in choices],
            )
    return None
