"""Записи, множества и два представления строк."""
from bisect import bisect_left
from dataclasses import dataclass
from enum import IntEnum


@dataclass
class Product:
    code: int
    name: str
    price_kopecks: int
    stock: int


def find_product(sorted_products, code):
    position = bisect_left(sorted_products, code, key=lambda product: product.code)
    if position < len(sorted_products) and sorted_products[position].code == code:
        return sorted_products[position]
    return None


class Day(IntEnum):
    MONDAY, TUESDAY, WEDNESDAY, THURSDAY, FRIDAY, SATURDAY, SUNDAY = range(7)


DAYS = ('Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс')


def ophthalmologist(day):
    return day in (Day.MONDAY, Day.TUESDAY, Day.FRIDAY)


def therapist(day):
    return day in (Day.MONDAY, Day.THURSDAY)


def either(day):
    return ophthalmologist(day) or therapist(day)


def both(day):
    return ophthalmologist(day) and therapist(day)


def only_ophthalmologist(day):
    return ophthalmologist(day) and not therapist(day)


def only_therapist(day):
    return therapist(day) and not ophthalmologist(day)


class LinkedString:
    """X[1] — голова, X[2] — первый свободный узел. 0 — конец цепочки."""

    def __init__(self, value):
        length = len(value)
        self.cells = [0, 3 if value else 0, 3 + 2 * length]
        for position, char in enumerate(value):
            link = 5 + 2 * position if position + 1 < length else 0
            self.cells.extend([link, char])
        # Один запасной свободный узел с нулевой ссылкой.
        self.cells.extend([0, ''])

    def __str__(self):
        parts = []
        cell = self.cells[1]
        while cell:
            parts.append(self.cells[cell + 1])
            cell = self.cells[cell]
        return ''.join(parts)

    def find(self, substring):
        """Возвращает индекс ссылки первого звена вхождения или None."""
        start = self.cells[1]
        if not substring:
            return start
        while start:
            cell = start
            for char in substring:
                if not cell or self.cells[cell + 1] != char:
                    break
                cell = self.cells[cell]
            else:
                return start
            start = self.cells[start]
        return None

    def delete_k_four(self):
        """Удаляет первое вхождение из четырёх символов, начиная с 'К'."""
        previous_link = 1  # Ссылка на голову корректно обрабатывает удаление с начала.
        while start := self.cells[previous_link]:
            if self.cells[start + 1] == 'К':
                node = start
                for _ in range(3):
                    node = self.cells[node]
                    if not node:
                        return False
                self.cells[previous_link] = self.cells[node]
                self.cells[node] = self.cells[2]
                self.cells[2] = start
                return True
            previous_link = start
        return False


def main():
    print('1. Записи')
    product = Product(105, 'Тетрадь', 8_000, 12)
    print(product.code, product.name, f'{product.price_kopecks // 100} руб.', product.stock)
    products = [product, Product(93, 'Линейка', 5900, 4), Product(110, 'Ручка', 4500, 20)]
    products.sort(key=lambda product: product.code)
    print('Коды после сортировки:', *(product.code for product in products))
    print('Поиск 105:', find_product(products, 105))
    print('Поиск 100:', find_product(products, 100))

    print('\n2. Множества')
    print('День: окулист, терапевт, кто-то, оба, только окулист, только терапевт')
    predicates = ophthalmologist, therapist, either, both, only_ophthalmologist, only_therapist
    for day in Day:
        print(DAYS[day], *(int(predicate(day)) for predicate in predicates))

    print('\n3. Строка «компьютер»')
    word = 'компьютер'
    print('Последовательно:', [len(word), *word.encode('cp1251')])
    print('Связно, с X[1]:', LinkedString(word).cells[1:])

    print('\n4. Поиск и удаление строки')
    string = LinkedString('АБРАКАДАБРА')
    print('Начальное звено вхождения «КАДА»:', string.find('КАДА'))
    print('Вхождение «КОТ»:', string.find('КОТ'))
    for original in ('КЛЕНБОР', 'АБРАКАДАБРА', 'ДОМКИТ', 'ЯНТАРЬ', 'КЛЕН'):
        string = LinkedString(original)
        deleted = string.delete_k_four()
        print(f'{original} → {str(string)!r}, удалено: {deleted}')


if __name__ == '__main__':
    main()
