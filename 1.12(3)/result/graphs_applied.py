"""Метод Форда–Фулкерсона (поиск цепи BFS) и анализ сети PERT."""
from collections import deque
from math import inf


def max_flow(edges, source, sink):
    residual = {}
    for u, v, capacity in edges:
        forward = residual.setdefault(u, {})
        backward = residual.setdefault(v, {})
        forward[v] = forward.get(v, 0) + capacity
        backward.setdefault(u, 0)
    flow, steps = 0, []
    while True:
        parent = {source: None}
        queue = deque([source])
        while queue and sink not in parent:
            u = queue.popleft()
            for v, remaining in residual[u].items():
                if remaining > 0 and v not in parent:
                    parent[v] = u
                    queue.append(v)
        if sink not in parent:
            return flow, steps, set(parent), residual
        path = [sink]
        while path[-1] != source:
            path.append(parent[path[-1]])
        path.reverse()
        arcs = list(zip(path, path[1:]))
        delta = min(residual[u][v] for u, v in arcs)
        narrow = [(u, v) for u, v in arcs if residual[u][v] == delta]
        for u, v in arcs:
            residual[u][v] -= delta
            residual[v][u] += delta
        flow += delta
        steps.append((path, delta, flow, narrow))


def pert(edges, source, sink):
    vertices = sorted({v for u, v, _ in edges} | {u for u, v, _ in edges})
    successors = {v: [] for v in vertices}
    indegree = dict.fromkeys(vertices, 0)
    for u, v, duration in edges:
        successors[u].append((v, duration))
        indegree[v] += 1
    queue = deque(v for v in vertices if indegree[v] == 0)
    early = dict.fromkeys(vertices, -inf)
    early[source] = 0
    order = []
    while queue:
        u = queue.popleft()
        order.append(u)
        for v, duration in successors[u]:
            early[v] = max(early[v], early[u] + duration)
            indegree[v] -= 1
            if indegree[v] == 0:
                queue.append(v)
    if len(order) != len(vertices):
        raise ValueError('Сеть PERT должна быть ациклической')
    late = dict.fromkeys(vertices, inf)
    late[sink] = early[sink]
    for u in reversed(order):
        for v, duration in successors[u]:
            late[u] = min(late[u], late[v] - duration)
    reserves = {(u, v): late[v] - early[u] - duration for u, v, duration in edges}

    def paths(u, prefix):
        if u == sink:
            yield prefix
        for v, _ in successors[u]:
            if reserves[u, v] == 0:
                yield from paths(v, [*prefix, v])

    return early, late, reserves, list(paths(source, [source]))


def show_flow(edges):
    flow, steps, reachable, residual = max_flow(edges, 'S', 'T')
    for path, increment, total, bottlenecks in steps:
        print(' → '.join(path), '| узкие места:',
              ', '.join(f'{u}→{v}' for u, v in bottlenecks),
              '| прибавка:', increment, '| поток:', total)
    print('Максимальный поток:', flow)
    print('Насыщенные дуги:', ', '.join(f'{u}→{v}' for u, v, _ in edges
                                      if residual[u][v] == 0))
    cut = [(u, v, capacity) for u, v, capacity in edges if u in reachable and v not in reachable]
    print('Разрез:', ', '.join(f'{u}→{v}' for u, v, _ in cut),
          '| пропускная способность:', sum(c for _, _, c in cut))
    assert flow == sum(c for _, _, c in cut)


def show_pert(edges):
    early, late, reserves, paths = pert(edges, 1, 5)
    print('Событие | ранний срок | поздний срок')
    for vertex, time in early.items():
        print(f'{vertex:7} | {time:11} | {late[vertex]:12}')
    print('Длительность:', early[5], 'дней')
    for path in paths:
        print('Критический путь:', ' → '.join(map(str, path)))
    print('Полные резервы работ:', ', '.join(f'{u}→{v}: {r}' for (u, v), r in reserves.items()))


def main():
    print('Задача 1')
    show_flow([('S', 'A', 2), ('S', 'B', 3), ('A', 'C', 2), ('B', 'C', 2),
               ('B', 'T', 1), ('C', 'T', 4)])
    print('\nЗадача 2')
    show_pert([(1, 2, 4), (1, 3, 6), (2, 3, 2), (2, 4, 3),
               (3, 4, 4), (3, 5, 4), (4, 5, 3)])
    print('\nЗадача 3')
    show_flow([('S', 'A', 4), ('S', 'B', 3), ('A', 'C', 2), ('A', 'B', 3),
               ('B', 'D', 4), ('C', 'D', 3), ('C', 'T', 2), ('D', 'T', 5)])
    print('\nЗадача 4')
    show_pert([(1, 2, 7), (1, 3, 6), (2, 4, 4), (3, 4, 5), (3, 5, 8), (4, 5, 4)])


if __name__ == '__main__':
    main()
