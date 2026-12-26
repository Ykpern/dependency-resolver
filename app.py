def resolve(registry, roots):
    visiting = set()
    visited = set()
    order = []

    def visit(name):
        if name in visiting:
            raise ValueError('Dependency cycle at ' + name)
        if name in visited:
            return
        if name not in registry:
            raise KeyError(name)
        visiting.add(name)
        for dep in registry[name]:
            visit(dep)
        visiting.remove(name)
        visited.add(name)
        order.append(name)
    for name in roots:
        visit(name)
    return order
if __name__ == '__main__':
    print(resolve({'app': ['http', 'json'], 'http': ['tls'], 'json': [], 'tls': []}, ['app']))
