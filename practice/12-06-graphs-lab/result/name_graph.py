"""Лабораторная работа по графам. python name_graph.py [фамилия имя] --help."""
import argparse
from collections import deque
from dataclasses import dataclass
from itertools import combinations
import json
from math import cos, inf, pi, sin
from pathlib import Path
import random
from statistics import median
from time import perf_counter


ALPHABET = 'АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ'
POSITION = {letter: i for i, letter in enumerate(ALPHABET, 1)}
EXAMPLES = [('Иванов', 'Иван'), ('Петрова', 'Анна'), ('Смирнов', 'Илья'), ('Романова', 'Мария')]
EXTRA_TEXT = 'Съешь же ещё этих мягких французских булок да выпей чаю'


def letters(text):
    return ''.join(letter for letter in text.upper() if letter in POSITION)


@dataclass
class Graph:
    vertices: list
    edges: list
    neighbors: dict[int, list[int]]
    adjacency: list
    incidence: list
    weights: list

    def labels(self, indices):
        return [self.vertices[index] for index in indices]


def build_graph(text):
    """Нумерует буквы по алфавиту и строит три формы хранения."""
    sequence = letters(text)
    vertices = sorted(set(sequence), key=POSITION.__getitem__)
    index = {letter: i for i, letter in enumerate(vertices)}
    edge_pairs = {tuple(sorted((index[a], index[b])))
                  for a, b in zip(sequence, sequence[1:]) if a != b}
    edges = sorted(edge_pairs)
    n = len(vertices)
    neighbors = {i: [] for i in range(n)}
    adjacency = [[0] * n for _ in vertices]
    incidence = [[0] * len(edges) for _ in vertices]
    weights = [[0 if i == j else inf for j in range(n)] for i in range(n)]
    for k, (a, b) in enumerate(edges):
        neighbors[a].append(b)
        neighbors[b].append(a)
        adjacency[a][b] = adjacency[b][a] = 1
        incidence[a][k] = incidence[b][k] = 1
        weights[a][b] = weights[b][a] = abs(POSITION[vertices[a]] - POSITION[vertices[b]])
    for row in neighbors.values():
        row.sort()
    return Graph(vertices, edges, neighbors, adjacency, incidence, weights)


def dfs(neighbors, roots):
    """Рекурсивный обход. Словарь родителей служит массивом пометок."""
    order, parents = [], {}
    checked = 0

    def visit(vertex, parent):
        nonlocal checked
        order.append(vertex)
        parents[vertex] = parent
        for neighbor in neighbors[vertex]:
            checked += 1
            if neighbor not in parents:
                visit(neighbor, vertex)

    for root in roots:
        if root not in parents:
            visit(root, None)
    return order, parents, checked


def bfs(neighbors, roots):
    """Ставит пометку при добавлении вершины в очередь."""
    order, parents = [], {}
    checked = 0
    for root in roots:
        if root in parents:
            continue
        parents[root] = None
        queue = deque([root])
        while queue:
            vertex = queue.popleft()
            order.append(vertex)
            for neighbor in neighbors[vertex]:
                checked += 1
                if neighbor not in parents:
                    parents[neighbor] = vertex
                    queue.append(neighbor)
    return order, parents, checked


def chain(parents, target):
    if target not in parents:
        return []
    path = []
    vertex = target
    while vertex is not None:
        path.append(vertex)
        vertex = parents[vertex]
    return path[::-1]


def floyd(weights):
    """Перебирает промежуточную вершину k и обновляет первый шаг маршрута."""
    n = len(weights)
    dist = [row[:] for row in weights]
    next_vertex = [[j if dist[i][j] < inf else None for j in range(n)] for i in range(n)]
    for k in range(n):
        for i in range(n):
            through = dist[i][k]
            for j in range(n):
                proposed = through + dist[k][j]
                if proposed < dist[i][j]:
                    dist[i][j] = proposed
                    next_vertex[i][j] = next_vertex[i][k]
    return dist, next_vertex


def shortest_weighted(next_vertex, i, j):
    if next_vertex[i][j] is None:
        return []
    path = [i]
    while i != j:
        i = next_vertex[i][j]
        path.append(i)
    return path


def diameter(dist):
    pairs = list(combinations(range(len(dist)), 2))
    maximum = max((dist[i][j] for i, j in pairs), default=0)
    return maximum, [(i, j) for i, j in pairs if dist[i][j] == maximum]


def euler_path(graph):
    """Строит эйлеров путь алгоритмом Хиерхольцера после проверки степеней."""
    odd = [v for v, neighbors in graph.neighbors.items() if len(neighbors) % 2]
    if len(odd) not in (0, 2):
        return [], odd
    stack, result = [odd[0] if odd else 0], []
    remaining = [set(row) for row in graph.neighbors.values()]
    while stack:
        u = stack[-1]
        if remaining[u]:
            v = min(remaining[u])
            remaining[u].remove(v)
            remaining[v].remove(u)
            stack.append(v)
        else:
            result.append(stack.pop())
    if len(result) != len(graph.edges) + 1:
        return [], odd
    return result[::-1], odd


def prefix_with_vertices(text, n):
    unique = set()
    for i, letter in enumerate(text, 1):
        unique.add(letter)
        if len(unique) == n:
            return text[:i]
    raise ValueError(f'В строке меньше {n} разных букв')


def timed(call, iterations, samples=7):
    results = []
    for _ in range(samples):
        start = perf_counter()
        for _ in range(iterations):
            call()
        results.append((perf_counter() - start) / iterations)
    return median(results)


def experiment_scale(text):
    rows = []
    expanded = letters(text + EXTRA_TEXT)
    for n in (5, 10, 15, 20):
        prefix = prefix_with_vertices(expanded, n)
        graph = build_graph(prefix)
        milliseconds = 1000 * timed(lambda: floyd(graph.weights), iterations=60)
        rows.append(dict(n=n, n_cubed=n**3, prefix=prefix, ms=milliseconds))
    return rows, build_graph(prefix_with_vertices(expanded, 20))


def experiment_lookup(graph):
    rng = random.Random(612)
    n = len(graph.vertices)
    queries = [(rng.randrange(n), rng.randrange(n)) for _ in range(1000)]

    def matrix():
        return sum(graph.adjacency[a][b] for a, b in queries)

    def lists():
        return sum(b in graph.neighbors[a] for a, b in queries)

    assert matrix() == lists()
    return dict(found=matrix(), matrix_us=1_000_000 * timed(matrix, 100),
                lists_us=1_000_000 * timed(lists, 100))


def draw_graph(graph, text, file):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(7.1, 3.2), layout='constrained')
    order = list(dict.fromkeys(letters(text)))
    positions = {}
    for i, label in enumerate(order):
        angle = pi * (1.05 - 1.85 * i / max(1, len(order) - 1))
        positions[label] = (1.8 * cos(angle), sin(angle))
    for a, b in graph.edges:
        u, v = graph.labels((a, b))
        x1, y1 = positions[u]
        x2, y2 = positions[v]
        ax.plot([x1, x2], [y1, y2], color='#507186', linewidth=1.6, zorder=1)
        ax.text((x1 + x2) / 2, (y1 + y2) / 2, str(graph.weights[a][b]),
                ha='center', va='center', color='#174861', fontsize=11, zorder=2,
                bbox=dict(facecolor='white', edgecolor='none', pad=1.1))
    for letter, (x, y) in positions.items():
        ax.scatter(x, y, s=440, color='#DCECF5', edgecolor='#2A5370', zorder=3)
        ax.text(x, y, letter, ha='center', va='center', fontsize=12, weight='bold', zorder=4)
    ax.set_aspect('equal')
    ax.margins(.13)
    ax.axis('off')
    fig.savefig(file, dpi=175)
    plt.close(fig)


def draw_scale(rows, file):
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6.8, 3.5), layout='constrained')
    ax.plot([row['n_cubed'] for row in rows], [row['ms'] for row in rows],
            marker='o', color='#285E7A', linewidth=2)
    for row in rows:
        ax.annotate(f'n = {row["n"]}', (row['n_cubed'], row['ms']),
                    xytext=(5, 7), textcoords='offset points', fontsize=9)
    ax.set_xlabel('n³')
    ax.set_ylabel('Медианное время одного запуска, мс')
    ax.grid(color='#DCE4E9')
    ax.margins(x=.13, y=.15)
    fig.savefig(file, dpi=175)
    plt.close(fig)


def run(surname, given, part, route, assets):
    surname, given = letters(surname), letters(given)
    if not surname or not given or part < 1:
        raise ValueError('Укажите русскую фамилию, имя и положительную длину части имени')
    text = surname + ' ' + given[:part]
    graph = build_graph(text)
    n, m = len(graph.vertices), len(graph.edges)
    source = graph.vertices.index(surname[0])
    target = graph.vertices.index(surname[-1])
    degrees = [len(row) for row in graph.neighbors.values()]
    assert sum(degrees) == 2 * m
    comparisons = []
    for algorithm in (dfs, bfs):
        order, _, inspected = algorithm(graph.neighbors, range(n))
        _, parents, _ = algorithm(graph.neighbors, [source])
        path = graph.labels(chain(parents, target))
        comparisons.append(dict(order=graph.labels(order), inspected=inspected, path=path, length=len(path)-1))
    distances, paths = floyd(graph.weights)
    farthest, furthest_pairs = diameter(distances)
    start, end = [graph.vertices.index(letter) for letter in route] if route else (0, n-1)
    weighted = graph.labels(shortest_weighted(paths, start, end))
    euler, odd = euler_path(graph)
    peer_rows = []
    for last, first in [(surname, given), *EXAMPLES]:
        peer = build_graph(last + first[:part])
        peer_diameter = diameter(floyd(peer.weights)[0])[0]
        peer_rows.append([last.title(), first[:part].title(), len(last), len(peer.vertices), len(peer.edges), peer_diameter])
    scaling, expanded = experiment_scale(surname + given)
    lookup = experiment_lookup(expanded)
    summary = dict(
        name=text, fullname=surname.title()+' '+given.title(), vertices=graph.vertices,
        edges=[[*graph.labels((a, b)), graph.weights[a][b]] for a, b in graph.edges],
        adjacency=graph.adjacency, incidence=graph.incidence, weights=graph.weights,
        neighbors=[graph.labels(row) for row in graph.neighbors.values()], degrees=degrees,
        memory=[n*n, n*m, n+2*m], traversal=comparisons, distances=distances,
        diameter=farthest, diameter_pairs=[graph.labels(pair) for pair in furthest_pairs],
        unweighted_pair=graph.labels([source, target]), weighted_path=weighted,
        weighted_length=distances[start][end], euler=graph.labels(euler),
        odd=graph.labels(odd), peers=peer_rows, scaling=scaling, lookup=lookup,
    )
    if assets:
        assets.mkdir(parents=True, exist_ok=True)
        draw_graph(graph, text, assets/'Граф.png')
        draw_scale(scaling, assets/'Время_Флойда.png')
        (assets/'measurements.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('surname', nargs='?', default='Абляшев')
    parser.add_argument('given', nargs='?', default='Доминик')
    parser.add_argument('--part', type=int, default=3, help='число первых букв имени')
    parser.add_argument('--route', nargs=2, metavar='БУКВА', help='пара букв для весового маршрута')
    parser.add_argument('--assets', type=Path, help='каталог для рисунков и измерений')
    args = parser.parse_args()
    try:
        s = run(args.surname, args.given, args.part,
                [letter.upper() for letter in args.route] if args.route else None, args.assets)
    except ValueError as exc:
        parser.error(str(exc))
    print('Граф:', s['name'])
    print('Вершины:', ', '.join(s['vertices']))
    print('Рёбра (вес):', ', '.join(f'{a}–{b} ({w})' for a, b, w in s['edges']))
    print('Степени:', ', '.join(f'{a}={d}' for a, d in zip(s['vertices'], s['degrees'])))
    print('Сумма степеней:', sum(s['degrees']))
    print('Ячейки, S / H / списки:', *s['memory'])
    for name, result in zip(('DFS', 'BFS'), s['traversal']):
        print(f'{name}:', ' '.join(result['order']), '| просмотрено:', result['inspected'])
        print('  цепь:', ' → '.join(result['path']), f'({result["length"]} рёбер)')
    print('Матрица кратчайших расстояний:')
    print('   ', ''.join(f'{letter:>4}' for letter in s['vertices']))
    for letter, row in zip(s['vertices'], s['distances']):
        print(f'{letter:>3}', ''.join(f'{value:4}' for value in row))
    print('Весовой путь:', ' → '.join(s['weighted_path']), '| длина:', s['weighted_length'])
    print('Диаметр:', s['diameter'], '| пары:', ', '.join('–'.join(pair) for pair in s['diameter_pairs']))
    print('Эйлеров путь:', ' → '.join(s['euler']) if s['euler'] else 'нет')
    print('Масштабирование (n, n³, мс):')
    for row in s['scaling']:
        print(f'  {row["n"]:2} {row["n_cubed"]:5} {row["ms"]:.4f}')
    print(f'1000 проверок: матрица {s["lookup"]["matrix_us"]:.2f} мкс, списки {s["lookup"]["lists_us"]:.2f} мкс')


if __name__ == '__main__':
    main()
