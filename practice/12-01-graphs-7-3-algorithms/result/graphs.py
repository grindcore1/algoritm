"""Практика 7.3. Обходы графа и алгоритм Флойда."""
import argparse
from collections import deque


def dfs(graph, roots):
    """Рекурсивный DFS. Ключ в parents одновременно служит пометкой."""
    order, parents = [], {}

    def visit(vertex, parent):
        parents[vertex] = parent
        order.append(vertex)
        for neighbor in graph[vertex]:
            if neighbor not in parents:
                visit(neighbor, vertex)

    for root in roots:
        if root not in parents:
            visit(root, None)
    return order, parents


def bfs(graph, roots):
    """BFS с пометкой вершины при добавлении в очередь."""
    order, parents = [], {}
    for root in roots:
        if root in parents:
            continue
        parents[root] = None
        queue = deque([root])
        while queue:
            vertex = queue.popleft()
            order.append(vertex)
            for neighbor in graph[vertex]:
                if neighbor not in parents:
                    parents[neighbor] = vertex
                    queue.append(neighbor)
    return order, parents


def restore_path(parents, target):
    if target not in parents:
        return []
    path = []
    vertex = target
    while vertex is not None:
        path.append(vertex)
        vertex = parents[vertex]
    return path[::-1]


def floyd(adjacency):
    n = len(adjacency)
    distances = [[0 if i == j else (1 if adjacency[i][j] else 999)
                  for j in range(n)] for i in range(n)]
    following = [[j if distances[i][j] != 999 else None
                  for j in range(n)] for i in range(n)]
    for k in range(n):
        for i in range(n):
            for j in range(n):
                candidate = distances[i][k] + distances[k][j]
                if candidate < distances[i][j]:
                    distances[i][j] = candidate
                    following[i][j] = following[i][k]
    return distances, following


def floyd_path(following, start, target):
    if following[start][target] is None:
        return []
    path = [start + 1]
    while start != target:
        start = following[start][target]
        path.append(start + 1)
    return path


def print_path(path):
    if path:
        print('Длина цепи:', len(path) - 1)
        print('Путь:', ' → '.join(map(str, path)))
    else:
        print('Цепи нет')


# На рисунке 1 прямая 1–4 частично скрыта кружком вершины 3.
GRAPH_EXAMPLE = {
    1: [2, 3, 4], 2: [1, 3], 3: [1, 2, 4, 5],
    4: [1, 3, 6], 5: [3, 6], 6: [4, 5],
}
MATRIX_EXAMPLE = [
    [0, 1, 1, 0, 0],
    [1, 0, 0, 1, 0],
    [1, 0, 0, 1, 1],
    [0, 1, 1, 0, 1],
    [0, 0, 1, 1, 0],
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', type=int, choices=range(1, 5))
    parser.add_argument('pair', type=int, nargs='*', metavar='ВЕРШИНА')
    parser.add_argument('--demo', action='store_true', help='использовать рисунок из задания')
    args = parser.parse_intermixed_args()
    pairs_used = (0,) if args.task == 1 else ((0, 2) if args.task == 2 or args.demo else (2,))
    if len(args.pair) not in pairs_used:
        parser.error('укажите две вершины a и b для запрашиваемого пути')
    try:
        n = (5 if args.task == 4 else 6) if args.demo else int(input())
        if n < 1:
            raise ValueError('число вершин должно быть положительным')
        pair = args.pair or ([1, n] if args.demo and args.task != 1 else [])
        if any(not (1 <= vertex <= n) for vertex in pair):
            raise ValueError('номера вершин должны лежать в диапазоне 1…n')
        if args.task == 4:
            if n >= 999:
                raise ValueError('для обозначения отсутствия пути числом 999 требуется n < 999')
            adjacency = MATRIX_EXAMPLE if args.demo else [
                list(map(int, input().split())) for _ in range(n)
            ]
            if any(len(row) != n or any(v not in (0, 1) for v in row) for row in adjacency):
                raise ValueError('ожидается матрица n×n из нулей и единиц')
            distances, following = floyd(adjacency)
            for row in distances:
                print(*row)
            a, b = pair
            print_path(floyd_path(following, a - 1, b - 1))
            return
        graph = GRAPH_EXAMPLE if args.demo else {
            vertex: list(map(int, input().split())) for vertex in range(1, n + 1)
        }
        if any(v not in graph for row in graph.values() for v in row):
            raise ValueError('списки смежности должны содержать номера от 1 до n')
    except (EOFError, ValueError) as error:
        parser.error(str(error) or 'неполный ввод')
    if args.task == 1:
        print(*dfs(graph, graph)[0])
    elif args.task == 2:
        print(*bfs(graph, graph)[0])
        if pair:
            a, b = pair
            print_path(restore_path(bfs(graph, [a])[1], b))
    else:
        a, b = pair
        path = restore_path(dfs(graph, [a])[1], b)
        if path:
            print('Цепь есть')
        print_path(path)


if __name__ == '__main__':
    main()
