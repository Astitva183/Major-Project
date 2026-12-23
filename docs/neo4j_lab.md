# Apple Silicon Neo4j lab

This Mac already has a populated, stopped instance under ignored `private/neo-lab`. Start at **Run**. The lab uses [Neo4j Community's macOS archive approach](https://neo4j.com/docs/operations-manual/current/installation/osx/), local Temurin ARM64 Java 21 and a dedicated default database. No Docker, global JVM, login service, paid account or changes to the application .env. Keep it on a trusted single-user machine. Check current security releases before reuse outside this isolated reproduction.

## Fresh installation only

Use a fresh checkout with the [verified O*NET import](occupation_import.md) and activated project environment. The lab checks both SHA-256 digests pinned in scripts/neo4j_lab.py before extraction. The archive URLs are versioned. Stop on mismatch. Never point this folder at another installation.

```sh
source .venv/bin/activate
python -m pip install neo4j==6.4.1
umask 077
mkdir -p private/neo-lab
curl -fLSs https://dist.neo4j.org/neo4j-community-5.26.20-unix.tar.gz -o private/neo-lab/neo.tar.gz
curl -fLSs 'https://github.com/adoptium/temurin21-binaries/releases/download/jdk-21.0.13.1%2B2/OpenJDK21U-jdk_aarch64_mac_hotspot_21.0.13.1_2.tar.gz' -o private/neo-lab/java.tar.gz
python -m scripts.neo4j_lab init
```

Initialization generates a unique password in a mode 0600 lab.env inside a mode 0700 directory. The initial Neo4j admin command briefly receives it as a process argument. Never share that file, shell traces or process captures. The wrapper passes only the lab URI, username and password as backend Neo4j overrides. Auth stays enabled. Bolt uses 127.0.0.1:17687 and HTTP uses 127.0.0.1:17474. The server uses 1–4 GiB heap and 512 MiB page cache. The original run verified archives before manual extraction and used the same configuration function. The combined init command is for fresh installs.

## Run

```sh
source .venv/bin/activate
python -m scripts.neo4j_lab start
python -m scripts.neo4j_lab import
python -m scripts.neo4j_lab verify
python -m scripts.neo4j_lab skills
# Inspect in Browser while running. Stop when finished.
python -m scripts.neo4j_lab stop
```

Import writes only the dedicated lab. Skip import for read-only checks after initial loading. Both generation and entity UID uniqueness constraints create backing indexes. Verify streams all properties and endpoints against the local source and checks three occupation traversals. Skills checks both constraints and online indexes and emits Mermaid with source-row comments. On failure check ports, local logs and available memory. Never clear a database to fix an import. A shell that automatically kills background processes can stop the lab early. Run the sequence in one terminal.

## Browser queries

Open [local Browser](http://127.0.0.1:17474/), use the lab Bolt address and neo4j login from the local file. Run these individually. Replace the generation if the verified source changes.

```cypher
:param g => 'onet-graph-v1:9cbedaf6d58a7e1df82a9f61e0416ccbfb9197aaf99f3dbad4695c2ac515b5bd'
```

```cypher
SHOW CONSTRAINTS;
SHOW INDEXES;
MATCH (g:CareerGraphGeneration {uid:$g}) RETURN properties(g);
MATCH (n:CareerGraphEntity {generation:$g}) RETURN n.kind,count(*) ORDER BY n.kind;
MATCH ()-[r {generation:$g}]->() RETURN type(r),count(*) ORDER BY type(r);
```

Choose graph view to explore real edges. Click an edge for file, row, scale and date.

```cypher
MATCH (o:Occupation {generation:$g})-[r:HAS_ESSENTIAL_SKILL|HAS_TRANSFERABLE_SKILL]->(s:Skill {generation:$g})
WHERE o.occupation_id IN ['29-1141.00','15-1252.00','17-2021.00']
  AND r.generation=$g AND r.scale_id='IM' AND r.recommend_suppress=false
RETURN o,r,s ORDER BY o.title,r.value DESC,s.name;
```

## Live sample · 23 December 2026

Three highest unsuppressed importance observations per occupation, ties alphabetical. Edge values are occupational ratings, never student assessments. Source rows in diagram order are ES = Essential Skills.txt and TS = Transferable Skills.txt.

```mermaid
flowchart LR
  N["Registered Nurses"] -->|4.12| P["Social Perceptiveness"]
  N -->|4.00| L["Active Listening"]
  N -->|4.00| C["Coordination"]
  D["Software Developers"] -->|4.00| S["Programming"]
  D -->|3.88| T["Critical Thinking"]
  D -->|3.62| J["Judgment and Decision Making"]
  A["Agricultural Engineers"] -->|4.00| L
  A -->|4.00| R["Reading Comprehension"]
  A -->|4.00| V["Speaking"]
```

| O*NET-SOC | Source observations |
|---|---|
| 29-1141.00 | TS 19752, ES 7904, TS 19754 |
| 15-1252.00 | TS 5724, ES 2294, TS 5738 |
| 17-2021.00 | ES 2864, ES 2862, ES 2868 |

Adapted from the [O*NET 31.0 Database](https://www.onetcenter.org/database.html), USDOL/ETA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Selected observations were reorganized into a graph. O*NET® is a USDOL/ETA trademark. No endorsement implied.
