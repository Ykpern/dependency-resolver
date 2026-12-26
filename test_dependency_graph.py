from dependency_graph import resolve
assert resolve({'a': ['b', 'c'], 'b': ['c'], 'c': []}, ['a']) == ['c', 'b', 'a']
try:
    resolve({'a': ['b'], 'b': ['a']}, ['a'])
except ValueError:
    pass
else:
    raise AssertionError('Cycle accepted')
print('Resolver tests passed')
