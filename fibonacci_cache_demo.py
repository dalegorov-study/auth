"""
    Задача №1. Кэш и последовательность Фибоначчи.
"""

from collections.abc import Callable
from functools import lru_cache
from time import perf_counter_ns


def fibonacci(n: int) -> int:
    """Возвращает F(n) для целого n >= 0."""
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


@lru_cache(maxsize=128)
def fibonacci_cached(n: int) -> int:
    """Сохраняет и переиспользует промежуточные значения F(n)."""
    if n < 2:
        return n
    return fibonacci_cached(n - 1) + fibonacci_cached(n - 2)


def print_timing(label: str, calculate: Callable[[int], int], n: int) -> None:
    started = perf_counter_ns()
    value = calculate(n)
    elapsed_ms = (perf_counter_ns() - started) / 1_000_000
    print(f'{label} — F({n}) = {value}, {elapsed_ms:.6f} мс')


def main() -> None:
    n = 41
    print_timing('Без кэша', fibonacci, n)

    print()

    fibonacci_cached.cache_clear()
    print_timing('Первый вызов с кэшем', fibonacci_cached, n)
    print(f'  {fibonacci_cached.cache_info()}')

    print()

    print_timing('Повторный вызов с прогретым кэшем', fibonacci_cached, n)
    print(f'  {fibonacci_cached.cache_info()}')


if __name__ == '__main__':
    main()
