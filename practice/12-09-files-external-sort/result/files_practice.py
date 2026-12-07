"""Практика по файлам. Запуск: python files_practice.py [номер задачи]."""
import argparse
from bisect import bisect_left
from contextlib import ExitStack
from dataclasses import dataclass
import heapq
from itertools import groupby, islice, zip_longest
from pathlib import Path
import random
from tempfile import TemporaryDirectory


def numbers(path, mode='r'):
    return path.open(mode, encoding='ascii', newline='\n')


def write_values(path, values):
    with numbers(path, 'w') as stream:
        return write_stream(stream, values)


def write_stream(stream, values):
    count = 0
    for value in values:
        stream.write(f'{value}\n')
        count += 1
    return count


def read_values(path):
    with numbers(path) as stream:
        return list(map(int, stream))


def direct_read(path, record_number, record_size):
    if record_number < 1:
        raise ValueError('Нумерация записей начинается с 1')
    with path.open('rb') as stream:
        stream.seek((record_number - 1) * record_size)
        data = stream.read(record_size)
    if len(data) != record_size:
        raise IndexError('Запись отсутствует')
    return data


def build_sparse_index(src, block_size):
    """Индекс содержит максимальный ключ блока и его байтовое смещение."""
    with src.open('rb') as stream:
        maxima, offsets = [], []
        while True:
            offset = stream.tell()
            block = list(islice(stream, block_size))
            if not block:
                return maxima, offsets
            maxima.append(int(block[-1]))
            offsets.append(offset)


def isam_lookup(src, index, block_size, key):
    maxima, offsets = index
    block = bisect_left(maxima, key)
    if block == len(maxima):
        return None
    with src.open('rb') as stream:
        stream.seek(offsets[block])
        for row in islice(stream, block_size):
            value = int(row)
            if value == key:
                return value
            if value > key:
                break
    return None


def merge_sorted_files(first, second, result):
    count = 0
    with numbers(first) as a, numbers(second) as b, numbers(result, 'w') as out:
        a, b = map(int, a), map(int, b)
        left, right = next(a, None), next(b, None)
        while left is not None and right is not None:
            count += 1
            if left <= right:
                out.write(f'{left}\n')
                left = next(a, None)
            else:
                out.write(f'{right}\n')
                right = next(b, None)
        if left is not None:
            out.write(f'{left}\n')
            write_stream(out, a)
        if right is not None:
            out.write(f'{right}\n')
            write_stream(out, b)
    return count


@dataclass
class Opens:
    reads: int = 0
    writes: int = 0

    def open(self, path, mode='r'):
        if mode == 'r':
            self.reads += 1
        else:
            self.writes += 1
        return numbers(path, mode)

    def __str__(self):
        return f'{self.reads} чтений + {self.writes} записей = {self.reads + self.writes} открытий'


def fixed_merged_runs(a, b, run_size, n):
    left, right = map(int, a), map(int, b)
    for remaining in range(0, n, 2 * run_size):
        yield heapq.merge(islice(left, run_size), islice(right, run_size))


def simple_merge_sort(src, dst, n, verbose=False):
    """Двухфазное слияние. Результат каждого разбиения — две половины файла."""
    counter = Opens()
    if n < 2:
        with counter.open(src) as inp, counter.open(dst, 'w') as out:
            out.writelines(inp)
        return counter
    with TemporaryDirectory(dir=dst.parent) as temp:
        a, b, merged = (Path(temp) / name for name in ('a', 'b', 'merged'))
        current, run_size, phase = src, 1, 0
        while run_size < n:
            runs = (n + run_size - 1) // run_size
            split = (runs // 2) * run_size
            with counter.open(current) as data, counter.open(a, 'w') as left, counter.open(b, 'w') as right:
                left.writelines(islice(data, split))
                right.writelines(data)
            if verbose:
                print(f'Цикл {phase + 1}, длина серии {run_size}. f₁ = {read_values(a)}, f₂ = {read_values(b)}')
            with counter.open(a) as left, counter.open(b) as right, counter.open(merged, 'w') as out:
                for run in fixed_merged_runs(left, right, run_size, n):
                    write_stream(out, run)
            if verbose:
                print('После слияния:', read_values(merged))
            current, run_size, phase = merged, 2 * run_size, phase + 1
        merged.replace(dst)
    return counter


def one_phase_merge_sort(src, dst, n):
    """Первое распределение, затем слияние сразу с распределением серий."""
    counter = Opens()
    if n < 2:
        with counter.open(src) as inp, counter.open(dst, 'w') as out:
            out.writelines(inp)
        return counter
    with TemporaryDirectory(dir=dst.parent) as temp:
        a, b, c, d = (Path(temp) / name for name in ('a', 'b', 'c', 'd'))
        with counter.open(src) as data, counter.open(a, 'w') as left, counter.open(b, 'w') as right:
            for index, line in enumerate(data):
                (left if index % 2 == 0 else right).write(line)
        run_size = 1
        while run_size < n:
            final = 2 * run_size >= n
            with ExitStack() as stack:
                left = stack.enter_context(counter.open(a))
                right = stack.enter_context(counter.open(b))
                even = stack.enter_context(counter.open(dst if final else c, 'w'))
                odd = None if final else stack.enter_context(counter.open(d, 'w'))
                for index, run in enumerate(fixed_merged_runs(left, right, run_size, n)):
                    write_stream(even if index % 2 == 0 else odd, run)
            a, b, c, d = c, d, a, b
            run_size *= 2
    return counter


def distribute_natural(current, a, b):
    with numbers(current) as data, numbers(a, 'w') as left, numbers(b, 'w') as right:
        previous = None
        out = left
        count = 0
        for line in data:
            value = int(line)
            if previous is None:
                count = 1
            elif value < previous:
                out.write('\n')
                out = right if out is left else left
                count += 1
            out.write(line)
            previous = value
        return count


def encoded_runs(stream):
    for separator, run in groupby(stream, key=lambda line: line == '\n'):
        if not separator:
            yield map(int, run)


def natural_merge_sort(src, dst):
    """Возвращает начальное число серий и число циклов слияния."""
    with TemporaryDirectory(dir=dst.parent) as temp:
        a, b, merged = (Path(temp) / name for name in ('a', 'b', 'merged'))
        current, cycles = src, 0
        runs_after = initial = distribute_natural(current, a, b)
        if initial <= 1:
            a.replace(dst)
            return initial, cycles
        while runs_after > 1:
            if cycles:
                distribute_natural(current, a, b)
            with numbers(a) as left, numbers(b) as right, numbers(merged, 'w') as out:
                previous, runs_after = None, 0
                for a_run, b_run in zip_longest(encoded_runs(left), encoded_runs(right), fillvalue=()):
                    for value in heapq.merge(a_run, b_run):
                        if previous is None or value < previous:
                            runs_after += 1
                        out.write(f'{value}\n')
                        previous = value
            current = merged
            cycles += 1
        merged.replace(dst)
    return initial, cycles


def replacement_selection_runs(values, memory):
    """Поток пар (номер серии, значение); в кучах вместе не больше memory записей."""
    remaining = iter(values)
    active = list(islice(remaining, memory))
    heapq.heapify(active)
    frozen = []
    run = 1
    for value in remaining:
        smallest = heapq.heappop(active)
        yield run, smallest
        heapq.heappush(active if value >= smallest else frozen, value)
        if not active:
            active, frozen = frozen, active
            run += 1
    while active:
        yield run, heapq.heappop(active)
    while frozen:
        yield run + 1, heapq.heappop(frozen)


def almost_sorted(n, rng):
    """Переставляем 10% непересекающихся пар из n/2 возможных."""
    values = list(range(n))
    indices = rng.sample(range(n), 2 * (n // 20))
    for a, b in zip(indices[::2], indices[1::2]):
        values[a], values[b] = values[b], values[a]
    return values


def external_experiment(src, directory, memory, fan_in, replacement=False):
    """Серия хранится в отдельном файле. Возвращает число логических передач."""
    def naive_runs(values):
        while batch := list(islice(values, memory)):
            yield sorted(batch)

    with numbers(src) as stream:
        values = map(int, stream)
        grouped = ((v for _, v in run) for _, run in
                   groupby(replacement_selection_runs(values, memory), key=lambda pair: pair[0]))
        runs = []
        transfers = 0
        for number, run in enumerate(grouped if replacement else naive_runs(values)):
            path = directory / f'initial-{number}.txt'
            transfers += 2 * write_values(path, run)
            runs.append(path)
    initial = len(runs)
    level = 0
    while len(runs) > 1:
        next_runs = []
        level += 1
        for offset in range(0, len(runs), fan_in):
            group = runs[offset:offset + fan_in]
            output = directory / f'merge-{level}-{offset}.txt'
            with ExitStack() as stack:
                inputs = [map(int, stack.enter_context(numbers(path))) for path in group]
                transfers += 2 * write_values(output, heapq.merge(*inputs))
            next_runs.append(output)
            for path in group:
                path.unlink()
        runs = next_runs
    return initial, level, transfers, runs[0]


def task1(directory, rng):
    path = directory / 'direct.bin'
    with path.open('wb') as stream:
        for i in range(1, 50_001):
            stream.write(i.to_bytes(200, 'little'))
    address = 1_000_000 + (12_345 - 1) * 200
    contents = int.from_bytes(direct_read(path, 12_345, 200), 'little')
    assert contents == 12_345
    print(f'Базовый адрес + смещение: {address}; смещение seek: {address - 1_000_000}; запись: {contents}')


def task2(directory, rng):
    src = directory / 'isam.txt'
    write_values(src, range(0, 200_000, 2))
    index = build_sparse_index(src, 100)
    keys = rng.sample(range(-100, 200_100), 1000)
    requested = set(keys)
    with numbers(src) as data:
        found = {value for value in map(int, data) if value in requested}
    results = [isam_lookup(src, index, 100, key) for key in keys]
    assert results == [key if key in found else None for key in keys]
    print(f'Блоков: {len(index[0])}; проверено 1000 ключей; найдено: {len(found)}; расхождений: 0')


def task3(directory, rng):
    a, b, result = (directory / name for name in ('a', 'b', 'merged'))
    comparisons = []
    for _ in range(100):
        first, second = [sorted(rng.sample(range(100_000), 1000)) for _ in range(2)]
        write_values(a, first)
        write_values(b, second)
        comparisons.append(merge_sorted_files(a, b, result))
        assert read_values(result) == sorted(first + second)
    print(f'100 пар: минимум {min(comparisons)}, среднее {sum(comparisons) / 100:.2f}, максимум {max(comparisons)}')
    write_values(a, range(0, 2000, 2))
    write_values(b, range(1, 2000, 2))
    assert merge_sorted_files(a, b, result) == 1999
    print('Чередующиеся значения: 1999 сравнений (верхняя граница достигается).')


def task4(directory, rng):
    src, dst = directory / 'source', directory / 'result'
    values = [33, 11, 44, 55, 22, 31, 43, 56]
    write_values(src, values)
    simple_merge_sort(src, dst, len(values), verbose=True)
    assert read_values(dst) == sorted(values)


def task5(directory, rng):
    src, dst = directory / 'source', directory / 'result'
    values = [rng.randrange(10**8) for _ in range(100_000)]
    expected = sorted(values)
    write_values(src, values)
    for label, algorithm in [('Двухфазное', simple_merge_sort), ('Однофазное', one_phase_merge_sort)]:
        counter = algorithm(src, dst, len(values))
        assert read_values(dst) == expected
        print(f'{label}: {counter}')


def task6(directory, rng):
    src, dst = directory / 'source', directory / 'result'
    n = 1_000_000
    cases = [('случайный', lambda: rng.sample(range(n), n)),
             ('отсортированный', lambda: range(n)),
             ('почти отсортированный', lambda: almost_sorted(n, rng))]
    for label, source in cases:
        write_values(src, source())
        runs, cycles = natural_merge_sort(src, dst)
        assert read_values(dst) == list(range(n))
        print(f'{label}: серий {runs}; средняя длина {n / runs:.3f}; циклов слияния {cycles}')


def task7(directory, rng):
    n, memory = 100_000, 1000
    for label in ('случайный', 'почти отсортированный'):
        averages, counts = [], []
        for _ in range(10):
            values = rng.sample(range(n), n) if label == 'случайный' else almost_sorted(n, rng)
            lengths = [sum(1 for _ in group) for _, group in
                       groupby(replacement_selection_runs(values, memory), key=lambda pair: pair[0])]
            assert sum(lengths) == n
            counts.append(len(lengths))
            averages.append(n / len(lengths))
        print(f'{label}: число серий по запускам {counts}; средняя длина {sum(averages) / 10:.2f}')


def task8(directory, rng, chart):
    n, memory, block = 100_000, 1000, 10
    src = directory / 'source'
    values = rng.sample(range(n), n)
    expected = sorted(values)
    write_values(src, values)
    labels = ['Блоки, 2 пути', 'Блоки, 100 путей', 'Замещение, 100 путей']
    measurements = []
    for label, fan_in, replacement in zip(labels, (2, memory // block, memory // block),
                                           (False, False, True)):
        initial, levels, transfers, result = external_experiment(src, directory, memory, fan_in, replacement)
        assert read_values(result) == expected
        result.unlink()
        print(f'{label}: серий {initial}; уровней слияния {levels}; передач {transfers}')
        measurements.append(transfers)
    if chart:
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(7.4, 3.8), layout='constrained')
        bars = ax.bar(labels, [value / 1000 for value in measurements],
                      color=['#285B74', '#3D7C8A', '#4E8A6D'])
        ax.bar_label(bars, padding=4)
        ax.set_ylabel('Логические передачи, тыс. записей')
        ax.set_ylim(0, max(measurements) / 1000 * 1.15)
        ax.grid(axis='y', alpha=.25)
        ax.set_axisbelow(True)
        fig.savefig(chart, dpi=160)
        plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task', type=int, nargs='?', choices=range(1, 9))
    parser.add_argument('--chart', type=Path, help='PNG для столбчатой диаграммы задачи 8')
    args = parser.parse_args()
    tasks = (task1, task2, task3, task4, task5, task6, task7, task8)
    for number in [args.task] if args.task else range(1, 9):
        print(f'\nЗадача {number}', flush=True)
        with TemporaryDirectory() as temp:
            if number == 8:
                task8(Path(temp), random.Random(9012 + number), args.chart)
            else:
                tasks[number - 1](Path(temp), random.Random(9012 + number))


if __name__ == '__main__':
    main()
