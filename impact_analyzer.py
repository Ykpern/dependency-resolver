"""Transitive dependency impact, depth and reverse dependency graph."""

from collections import defaultdict, deque

def reachable(registry, roots):
    seen, queue = set(), deque(roots)
    while queue:
        node = queue.popleft()
        if node in seen:
            continue
        if node not in registry:
            raise ValueError("Unknown dependency: " + node)
        seen.add(node)
        queue.extend(registry[node])
    return seen

def analyze(data):
    registry = data["registry"]
    active = reachable(registry, data["roots"])
    reverse = defaultdict(set)
    for package in active:
        for dependency in registry[package]:
            reverse[dependency].add(package)
    impact = {}
    for package in sorted(active):
        affected = reachable({name: reverse[name] for name in active}, [package])
        impact[package] = sorted(affected - {package})
    depths = {}
    queue = deque((r, 0) for r in data["roots"])
    while queue:
        name, depth = queue.popleft()
        if name in depths:
            continue
        depths[name] = depth
        queue.extend((dep, depth + 1) for dep in registry[name])
    return {"impact": impact, "depth": depths, "unused": sorted(set(registry) - active)}
