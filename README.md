# Dependency Resolver

[![Tests](https://github.com/Ykpern/dependency-resolver/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/dependency-resolver/actions/workflows/tests.yml)

Resolving dependencies is about more than placing packages in a list: changing a shared library may affect several components. This graph-based project exposes both install order and the reverse impact of a dependency.

## How it works

The resolver walks dependencies before dependants to build an installation order and detects invalid graph references. The report captures shared and unused packages. The impact analyzer constructs reverse adjacency and performs graph traversal for each active package, then calculates minimum discovery depth from roots.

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

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/dependency-resolver.git
cd dependency-resolver
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`registry` maps package names to dependency lists, and `roots` selects which part of the graph should be resolved.

| Field | Shape in the fixture |
| --- | --- |
| `registry` | object (5 keys) |
| `roots` | array (1 item; string) |

The shipped input in `examples/scenario.json` is reproduced below.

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

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `install_order` | Dependency-safe order | `["tls", "http", "cache", "app"]` |
| `unused` | Packages not needed by the selected roots | `["unused"]` |
| `engineering_analysis.impact` | Transitive dependants per package | `{"app": [], "cache": ["app"], "http": ["app"], "tls": ["app", "cache", "http"]}` |

The `engineering_analysis` section comes from `impact_analyzer.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Add a shared dependency to two root descendants and inspect the reverse impact list. Try a cycle to exercise validation.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`dependency_graph.py`](dependency_graph.py) | Resolve installation ordering. |
| [`resolution_report.py`](resolution_report.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`impact_analyzer.py`](impact_analyzer.py) | Traverse reverse dependencies. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `impact_analyzer.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_impact_analyzer.py`](test_impact_analyzer.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['impact']['tls'], ['app', 'cache', 'http'])
self.assertEqual(report['unused'], ['unused'])
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_dependency_graph.py
python test_resolution_report.py
python test_server.py
python test_impact_analyzer.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

Version ranges, platform markers and conflicting constraints are outside the model; package names are graph nodes rather than actual downloaded software.
