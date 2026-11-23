"""Sieve of Eratosthenes for primes below a bound."""


def primes_below(limit):
    marked = [True] * limit
    marked[0:2] = [False] * min(limit, 2)
    for number in range(2, int(limit ** 0.5) + 1):
        if marked[number]:
            for multiple in range(number * number, limit, number):
                marked[multiple] = False
    return [number for number, alive in enumerate(marked) if alive]
