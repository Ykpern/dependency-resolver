"""Resolve dependency sets, compute graph depth and fan-in, distinguish direct and transitive dependencies, and identify unused registry entries."""
from collections import Counter
from dependency_graph import resolve

def base_run(data):
    registry = data['registry']
    roots = data['roots']
    order = resolve(registry, roots)
    used = set(order)
    reverse = Counter((d for k in used for d in registry[k]))
    depth = {}
    for name in order:
        depth[name] = 1 + max((depth[d] for d in registry[name]), default=0)
    return {'install_order': order, 'depth': depth, 'shared_dependencies': sorted((d for d, n in reverse.items() if n > 1)), 'unused': sorted(registry.keys() - used), 'direct': sorted({d for r in roots for d in registry[r]}), 'transitive': sorted(used - set(roots) - {d for r in roots for d in registry[r]})}


from impact_analyzer import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
