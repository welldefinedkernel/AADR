# `aadr` (Agentic Architectural Decision Records) — Project Spec

## 1. Mission & Product Scope

`aadr` is a standalone, language-agnostic engine for agent-driven software development. When a coding agent is asked to implement a new  feature in an active repository, `aadr` supplies a structured  readiness packet—blast radius, mandatory active architectural decisions, legacy precedents to avoid, rejected alternatives, canonical golden exemplars, and undocumented decision gaps—so the agent designs and integrates cleanly on the first pass.

This is the **long-term product vision**. The initial baseline is a source-code graph following CodexGraph, queried through Relate's native tools. Architectural-decision modeling and the full readiness packet are deferred until the simpler baseline has been validated.

* **Target Compatibility:** Any Git repository regardless of programming language (TypeScript, Rust, C#, Go, polyglot, etc.) is the long-term goal. CodexGraph's published schema targets Python; initial AADR extraction support must be explicitly documented per language rather than assumed.
* **Distribution:** Standalone Python CLI tool managed with `uv` (`uv tool install aadr` / `uvx aadr`). Target repositories never add Python to their own build or runtime dependencies.
* **Optional Eval Extra:** Benchmarking and replay dependencies live behind `pip install aadr[eval]` (or `uv` optional dependency group) to keep runtime lean.
* **Testbed:** Developed in parallel alongside a non-Python, systems-heavy, art-light game repository to generate real multi-file feature PRs and agent feedback.

---

## 2. Core Architectural Principles & Ownership Boundaries

1. **Source of Truth vs. Query Cache:**
   * Repository source files are the **source of truth for the initial code graph**. The graph stores extracted structure and references back to source, not a separately maintained copy of the code.
   * `.aadr/decisions/*.md` remains the planned **human-reviewed source of truth for architectural decisions**, but decision schemas, graph integration, and Curator workflows are deferred.
   * `.aadr/graph_store/` (embedded **Relate by Neo4j** directory store) is a **`.gitignore`d, local, rebuildable query index**.
2. **No Direct Agent Writes to the Database:**
   * **Separate Indexing (CLI):** `aadr sync` deterministically extracts code symbols and relationships from supported repository source files and executes idempotent Cypher upserts into Relate through its Python API. Agents edit source files, not graph records; Relate's own MCP server is configured read-only for agent queries.
3. **Automatic Sync & Staleness Safety Net:**
   * `aadr init` installs thin, non-blocking local Git hooks (`post-commit`, `post-merge`, `post-checkout`) that run `aadr sync --quiet || true` without overwriting existing hooks.
   * Relate stores `last_indexed_sha`. Git hooks trigger incremental syncs after commits, merges, and branch switches. Before graph-backed AADR CLI commands query the index, they compare `last_indexed_sha` against `git rev-parse HEAD` and sync if needed. The AADR agent skill also instructs agents to run `aadr sync` before querying Relate's native MCP tools; its live read-only directory connection then sees the latest commits.
   * `aadr init` also scaffolds `.github/workflows/aadr-validate.yml` to validate code-graph extraction and integrity on GitHub PRs affecting supported source files.

| Component | Location | Tracked in Target Git? | Role |
| :--- | :--- | :--- | :--- |
| **`aadr` Python Package** | Standalone CLI (`uv`) | No | `GraphStore`, deterministic code indexer, AADR workflow CLI, packaged templates, optional `[eval]` harness. |
| **Repository Source Files** | Target repository | **Yes** | Authoritative code from which the initial graph is extracted. |
| **Decision Records (Future)** | `.aadr/decisions/*.md` | **Yes** | Human-reviewed architectural decisions; not part of the baseline graph. |
| **Relate Directory Store** | `.aadr/graph_store/` | **No (`.gitignore`)** | Local embedded code graph and Cypher query engine. |
| **Agent Scaffolding & CI** | Repo root (host-appropriate Relate MCP config, AADR agent skill, `.github/workflows/aadr-validate.yml`) | **Yes** | Connects agents to Relate's native read-only MCP tools, guides AADR CLI workflows, and validates PRs. |
| **Local Git Hooks** | `.git/hooks/` | **No** | Triggers non-blocking `aadr sync --quiet` on commits, pulls, and branch switches. |

---

## 3. Initial Graph Data Model — CodexGraph Baseline

**Source:** [CodexGraph: Bridging Large Language Models and Code Repositories via Code Graph Databases](https://arxiv.org/abs/2408.03910), specifically [Section 3.1](https://arxiv.org/html/2408.03910v3#S3.SS1) and [Appendix A.1](https://arxiv.org/html/2408.03910v3#A1.SS1). The schema below summarizes the paper's Python-specific model, not an architectural-decision ontology.

### A. Node Types

The paper defines six node types. All listed attributes have type `String`.

| Node Label | Represents | Attributes |
| :--- | :--- | :--- |
| `MODULE` | A Python module; `name` is its dotted module name. | `name`, `file_path` |
| `CLASS` | A class definition. | `name`, `file_path`, `signature`, `code` |
| `FUNCTION` | A function outside a class. | `name`, `file_path`, `code`, `signature` |
| `METHOD` | A method belonging to a class; `class` identifies its owning class. | `name`, `file_path`, `class`, `code`, `signature` |
| `FIELD` | A class field; `class` identifies its owning class. | `name`, `file_path`, `class` |
| `GLOBAL_VARIABLE` | A module-level variable; `code` identifies its defining source segment. | `name`, `file_path`, `code` |

Although Appendix A.1 describes `code` as source text, Section 3.1 specifies storing an **index/reference to the corresponding source fragment**, rather than duplicating the code in the graph.

### B. Relationship Types

| Relationship | Source | Target | Meaning |
| :--- | :--- | :--- | :--- |
| `CONTAINS` | `MODULE` | `CLASS`, `FUNCTION`, or `GLOBAL_VARIABLE` | Module membership, including cross-file visibility resolved through imports/re-exports. |
| `HAS_METHOD` | `CLASS` | `METHOD` | Associates a class with a method. |
| `HAS_FIELD` | `CLASS` | `FIELD` | Associates a class with a field. |
| `INHERITS` | `CLASS` | `CLASS` | Points from the derived class to its base class. |
| `USES` | `FUNCTION` or `METHOD` | `GLOBAL_VARIABLE` or `FIELD` | Records use of a variable or field; **not a function-call edge**. |

`USES` also has two string attributes: `source_association_type` (`FUNCTION` or `METHOD`) and `target_association_type` (`GLOBAL_VARIABLE` or `FIELD`), matching its endpoint types. No additional relationship attributes are specified in Appendix A.1.

### C. Extraction & AADR Implementation Notes

* **Paper's indexing approach:** First perform a shallow scan to extract symbols, metadata, and locally resolvable relationships. Then resolve cross-file relationships, including relative imports, re-exports, inheritance, and inherited fields/methods.
* **Language support:** Reuse the six labels and five relationships as the starting vocabulary. Each supported non-Python language needs an explicit mapping and documented extraction limits; the paper does not establish language-agnostic extraction. Report unsupported files and unresolved relationships rather than inventing graph facts.
* **AADR storage conventions (not additions from the paper):** Use repository-relative paths, source-fragment locations, and deterministic scoped identities that distinguish same-named symbols. Keep source-file hashes and `last_indexed_sha` as indexing metadata for incremental sync; these are not new domain node types.

---

## 4. Key Technical Abstractions & Constraints

### A. Swappable `GraphStore` Protocol (Default: Relate by Neo4j)
Decouple indexing and code-graph traversal behind a Python `GraphStore` `Protocol` (`upsert_nodes`, `upsert_edges`, `expand_subgraph`, `get_meta`, `set_meta`). Agent access to the raw graph uses Relate's own MCP server rather than an AADR-owned MCP wrapper.
* **Default Adapter:** `relate-db` (`import relate`).
* **Relate Implementation Rules:**
  * Always use a **directory store** (`./.aadr/graph_store`) so `relate serve --read-only=live` can read beside the AADR sync writer and follow its commits. Do not use a single `.rl` file for this concurrent reader/writer setup.
  * Configure the host to launch Relate's native MCP server against this store with `--read-only=live`. Its `read_cypher` and `get_schema` tools provide generic graph access; AADR's CLI owns extraction, sync, and graph validation.
  * Start with symbol/property lookup and Cypher `MATCH` traversals over the CodexGraph schema. Do not require vector indexes or an embedding model for the baseline.

### B. Deferred Extension — Asymmetric `EmbeddingProvider`
Embeddings are **not part of the initial CodexGraph baseline**. If dense retrieval or a custom JEPA encoder is introduced later, use an asymmetric interface rather than a flat `embed(text)`:

```python
from typing import Protocol

class EmbeddingProvider(Protocol):
    model_id: str
    dimension: int

    def encode_node(self, text: str, node_type: str) -> list[float]:
        """Target-side encoding during `aadr sync`."""
        ...

    def predict_target(self, feature_spec: str, target_type: str) -> list[float]:
        """Query-side encoding during `prepare_feature_brief`."""
        ...
```

**Current plan:** after evaluating the graph baseline with the replay harness, introduce embeddings if retrieval misses show that semantic discovery is needed. Start with `FUNCTION`, `METHOD`, and `CLASS` nodes; consider module summaries only if evaluation supports it. Keep relationships and `FIELD`/`GLOBAL_VARIABLE` nodes out of the initial embedding scope, and use graph traversal for structural context. The embedding text must be assembled from source via the stored references, not from copied `code` properties. Specify model metadata, migration policy, and evaluation criteria with that extension; do not implement embedding adapters or re-embedding logic in the baseline.

### C. CLI & Agent Access Surface
* **CLI Commands:**
  * `aadr init` — scaffolds the `.gitignore` entry for `.aadr/graph_store/`, a Relate MCP config snippet for the selected agent host, the AADR code-navigation skill, non-blocking local Git hooks, and `.github/workflows/aadr-validate.yml`.
  * `aadr sync` — deterministic incremental code indexer using the six node types and five relationships in Section 3; updates changed source files, re-resolves affected cross-file relationships, and prunes deleted symbols.
  * `aadr validate` — checks node attributes, allowed relationship endpoints, `USES` association attributes, and source-reference integrity against the indexed revision.
* **Deferred Product Workflows:**
  * Feature readiness packets, architectural plan verification, decision lookups, and Curator scaffolding require a future decision-model extension. They are not baseline commands or claims of the code graph.
* **Agent Graph Access (Relate-native MCP, Read-Only):**
  * `relate serve --mcp stdio --database ./.aadr/graph_store --read-only=live` exposes Relate's built-in `read_cypher` and `get_schema` tools directly to the agent host. No AADR MCP server or duplicate graph tools are needed.
  * The AADR skill instructs agents to run `aadr sync` before querying those tools, then use the published schema for code navigation and read the referenced source fragments as needed.

---

## 5. Week 1 Milestones (Build Now)

Scope Week 1 strictly to the **package skeleton, CodexGraph baseline schema, Relate `GraphStore`, and deterministic `aadr sync` indexer**. Do not build decision-graph extensions, embeddings, an MCP server, Langfuse tracing, or the replay eval harness in Week 1; configure Relate's native MCP server in Week 3.

### Week 1 Concrete Deliverables
1. **Standalone `uv` Python Package Layout (`aadr`):**
   * `pyproject.toml` with CLI entry point `aadr`, Python `>=3.11`, core deps (`relate-db`, `pydantic`, a parser for the first supported language, and a CLI framework such as `typer`/`click`), and optional `[eval]` extra.
   * Clean module split: `aadr/models/` (Pydantic schemas), `aadr/store/` (`GraphStore` protocol + `RelateGraphStore`), `aadr/indexer/` (source scanner, language-specific extractor, cross-file resolver), `aadr/cli/`, `aadr/templates/` (placeholder folder for Week 3 scaffolding). Do not add a FastMCP dependency or AADR MCP server.
2. **CodexGraph Baseline Schema:**
   * Define and test models for `MODULE`, `CLASS`, `FUNCTION`, `METHOD`, `FIELD`, and `GLOBAL_VARIABLE`, including the attributes in Section 3.
   * Validate `CONTAINS`, `HAS_METHOD`, `HAS_FIELD`, `INHERITS`, and `USES` endpoint types and `USES` association attributes.
   * Define deterministic scoped identities and source-reference storage without adding new domain node or relationship types.
3. **Relate Directory Store Adapter (`RelateGraphStore`):**
   * Initialize identity constraints and lookup indexes for the baseline schema inside `.aadr/graph_store/`.
   * Implement idempotent `MERGE`-based node/edge upserts, source-file hash and `last_indexed_sha` metadata tracking, and stale-symbol/relationship pruning when source files change or disappear.
4. **Deterministic `aadr sync` Pipeline:**
   * Walk tracked repository files and extract the baseline symbols and local relationships for the first supported language; report unsupported files explicitly.
   * Resolve cross-file containment, variable/field use, inheritance, and inherited member relationships where supported by the extractor.
   * Skip reparsing unchanged source files using file hashes, while re-resolving relationships affected by changed or deleted definitions.
   * Publish `last_indexed_sha` only after a successful sync; report extraction/resolution limitations rather than silently presenting incomplete indexing as complete.
5. **Initial Live Smoke Test (Parallel Game Repo):**
   * Run `aadr sync` against a small real code slice of the game repository using an extractor for its language. Document how its constructs map to the Python-oriented baseline and any unsupported constructs.

### Week 1 Exit Criteria
* `aadr sync` builds `.aadr/graph_store/` from scratch for the first supported language, with extraction coverage and limitations reported.
* Re-running `aadr sync` with no changes reparses **zero** unchanged files and creates no duplicate symbols or relationships.
* Modifying, renaming, or deleting a source file updates/prunes its symbols and affected cross-file relationships on re-sync.
* Direct Cypher queries confirm module membership, class methods/fields, derived-to-base inheritance, and function/method use of variables/fields; source references resolve to the correct code fragments.
* Tests cover the six node types, five relationship types, same-named symbols in different scopes, incremental sync, cross-file resolution, and Relate store CRUD.

---

## 6. Upcoming Weeks Context (Do Not Overbuild in Week 1)

* **Week 2:** Implement `aadr validate` and validate code-navigation queries against real tasks: locating definitions, listing class members, tracing inheritance, and finding variable/field use. Improve cross-file resolution within the baseline schema before adding graph types.
* **Week 3:** Implement `aadr init` scaffolding: a Relate MCP config snippet for the selected host using `relate serve --mcp stdio --database ./.aadr/graph_store --read-only=live`, the AADR code-navigation skill, non-blocking Git hooks, and graph-validation GitHub Action. Document/install the Relate agent skill (`relate skill install`) rather than duplicating Relate's Cypher guidance. No AADR MCP server or Langfuse tracing.
* **Week 4:** Build `[eval]` historical feature-PR replay harness on 10–15 completed game-repo PRs measuring relevant-code retrieval recall, source-reference correctness, and exploratory turns before first edit. Do not claim architectural-decision compliance without a decision model.
* **Later Extensions (Not Baseline Commitments):** Revisit architectural decisions and curation, richer dependency relationships, Git co-change signals, and embedding-based retrieval after evaluating the baseline. A custom Czech JEPA encoder (`encode_node`) + latent predictor (`predict_target`) remains a possible Month 4 experiment, not a requirement of the initial schema.
