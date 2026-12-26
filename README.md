# Dependency Resolver

Resolving dependencies is about more than placing packages in a list: changing a shared library may affect several components. This graph-based project exposes both install order and the reverse impact of a dependency.

[![Tests](https://github.com/Ykpern/dependency-resolver/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/dependency-resolver/actions/workflows/tests.yml)

## Forward ordering and reverse impact

The resolver walks dependencies before dependants to build an installation order and detects invalid graph references. The report captures shared and unused packages. The impact analyzer constructs reverse adjacency and performs graph traversal for each active package, then calculates minimum discovery depth from roots.

A visited set avoids redundant graph traversal, whereas cycle detection distinguishes an active dependency path from an already completed node. The reverse graph answers a different question: what might need rebuilding?

### Reverse dependency impact

The impact analyzer derives an active subgraph, reverses its edges and explores each package's transitive dependants.

```mermaid
flowchart LR
    A["Registry and selected roots"] --> B["Traverse reachable dependencies"]
    B --> C{"Unresolved package?"}
    C -->|Yes| X["Reject invalid graph"]
    C -->|No| D["Build active package set"]
    D --> E["Reverse dependency edges"]
    D --> F["Breadth-first depth from roots"]
    D --> G["Find unused registry entries"]
    E --> H["For each package traverse reverse graph"]
    H --> I["Exclude package itself from impact"]
    I --> J["Impact map"]
    F --> K["Depth and unused packages"]
    G --> K
    J --> L["Engineering report"]
    K --> L
```

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`dependency_graph.py`](dependency_graph.py) | Resolve installation ordering | `resolve` |
| [`resolution_report.py`](resolution_report.py) | Order and impact map (scenario orchestration) | `base_run`, `run` |
| [`impact_analyzer.py`](impact_analyzer.py) | Traverse reverse dependencies | `reachable`, `analyze` |

## The diamond-shaped dependency graph

Both `http` and `cache` depend on `tls`, while `app` needs both. Installation starts with `tls` and ends with `app`. Reverse impact identifies all three dependants of `tls`, and `unused` is not installed.

`registry` maps package names to dependency lists, and `roots` selects which part of the graph should be resolved.

Input from [`examples/scenario.json`](examples/scenario.json):

```json
{
  "registry": {
    "app": [
      "http",
      "cache"
    ],
    "http": [
      "tls"
    ],
    "cache": [
      "tls"
    ],
    "tls": [],
    "unused": []
  },
  "roots": [
    "app"
  ]
}
```

| Measurement | Result | Report field |
| --- | --- | --- |
| Dependency-safe order | `["tls", "http", "cache", "app"]` | `install_order` |
| Packages not needed by the selected roots | `["unused"]` | `unused` |
| Transitive dependants per package | `{"app": [], "cache": ["app"], "http": ["app"], "tls": ["app", "cache", "http"]}` | `engineering_analysis.impact` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/dependency-resolver.git
cd dependency-resolver
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Add a shared dependency to two root descendants and inspect the reverse impact list. Try a cycle to exercise validation.

## Model assumptions and limits

Version ranges, platform markers and conflicting constraints are outside the model; package names are graph nodes rather than actual downloaded software.

## Algorithm verification

[`test_impact_analyzer.py`](test_impact_analyzer.py) checks the sample invariants, including:

```python
self.assertEqual(report['impact']['tls'], ['app', 'cache', 'http'])
self.assertEqual(report['unused'], ['unused'])
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_dependency_graph.py
python test_resolution_report.py
python test_server.py
python test_impact_analyzer.py
python test_client.py
python test_batch_runner.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
