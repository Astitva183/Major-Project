# Occupational knowledge graph (v1)

**Current graph.** The [SK4 overlay](skill_model/sk4/README.md#versioned-occupational-graph) adds versioned knowledge, tasks, detailed activities, education, job zones, related occupations and derived families. Import the base below before applying the overlay. The original graph remains the source for frozen neural representations.

[Audited graph projections](methodology_audit.md#2-source-to-consumer-ledger) separate the Neo4j mirror, 39,540 research observations, 2,082 valid one-hop MiniLM comparison slots and 31,632 training triples for the primary sampled model.

For the tested Apple Silicon installation, dedicated lab commands, live
query results and diagram, see [Neo4j lab](neo4j_lab.md).

The graph builds from the **verified local O*NET 31.0 catalogue**. The application builds the graph in memory. Neo4j is an optional mirror with no import or connection on app startup.

## Schema

| Node label | Identity within a catalogue generation |
| --- | --- |
| Occupation | O*NET-SOC code |
| Skill | O*NET element ID |
| Interest | O*NET element ID |
| Activity | O*NET element ID |
| Software | O*NET category element ID + SHA-256 of exact workplace example |

All entity nodes use the additional label `CareerGraphEntity` and a unique
`uid` prefixed by graph schema and catalogue generation. Each relationship
retains its original source file and row, and (when available) scale, value,
date, suppression/relevance flags and statistical fields.

```text
(Occupation)-[:HAS_CAREER_INTEREST]->(Interest)
(Occupation)-[:HAS_SPECIFIC_INTEREST]->(Interest)
(Occupation)-[:HAS_ESSENTIAL_SKILL]->(Skill)
(Occupation)-[:HAS_TRANSFERABLE_SKILL]->(Skill)
(Occupation)-[:HAS_WORK_ACTIVITY]->(Activity)
(Occupation)-[:USES_SOFTWARE]->(Software)
```

Different observations (e.g. importance versus level) stay separate even
for identical endpoints. Missing relationship families are listed explicitly
on the occupation. Individual null-valued properties become absent
properties in Neo4j, not zero or false. The `CareerGraphGeneration` metadata
node records the source URL, release, attribution, checksum and US scope.
Neither occupational ratings nor graph edges are proof of student skill
possession, aptitude or Indian eligibility.

The selected O*NET tables do not include knowledge/education observations,
verified local pathways or student–career interactions. These are not
fabricated. Adding a source family requires a separately validated import.
No GCN/GMF model training or ranking change is included.

## Local setup and dry run

From the repository root, with the project's Python virtual environment
active and foundation dependencies installed, first follow
[O*NET import](occupation_import.md#obtain-and-import-locally).

```sh
python -m scripts.build_graph
```

A missing or damaged catalogue gives a nonzero exit and no database
connection. A valid catalogue prints counts and attribution. A dry run
needs neither Neo4j nor the optional driver.

## Import to an existing local Neo4j database

Install the graph extra into the same environment:

```sh
python -m pip install -e ".[graph]"
```

Start your own Neo4j database and set the following backend-only values in
the ignored root `.env` (use your own password):

```dotenv
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=
```

Run only when the chosen database is authorized for this import:

```sh
python -m scripts.build_graph --import-neo4j --database neo4j
```

The command writes uniqueness constraints first, then imports the generation
in one managed transaction using parameterized batches and stable IDs. The
generation is isolated from previous ones; reruns merge the same IDs, and
no old generations or unrelated nodes are deleted. Large imports require
sufficient transaction memory. The application traverses the corresponding in-memory graph without opening a Neo4j connection.

### Inspect in Neo4j Browser

Copy the graph_generation from the dry-run report; use it as the parameter
`$generation`:

```cypher
MATCH (g:CareerGraphGeneration {uid: $generation})
RETURN g;
```

```cypher
MATCH (o:CareerGraphEntity:Occupation {generation: $generation})
      -[r]->(n:CareerGraphEntity {generation: $generation})
WHERE o.occupation_id = '15-1252.00'
RETURN o, r, n LIMIT 40;
```

Check source metadata, relationship/type counts, and repeat the import to
confirm counts do not grow before using the graph in later milestones.
The Python service also provides `occupation_connections` with explicit
catalogue generation and occupation ID; it does not silently use stale data.

## Verification boundary

The automated tests use a synthetic catalogue and mock the Neo4j driver
transaction interface. The full-release dry run on 2026-12-23 verified 10,050 entity nodes and 251,592
relationships. Two live Community imports subsequently passed full verification.
