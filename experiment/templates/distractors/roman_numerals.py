"""Conversion between integers and Roman numerals."""

ROMAN_VALUES = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"),
                (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
                (5, "V"), (4, "IV"), (1, "I")]


def to_roman(number):
    if number <= 0:
        raise ValueError("Roman numerals start at 1")
    parts = []
    for value, symbol in ROMAN_VALUES:
        while number >= value:
            parts.append(symbol)
            number -= value
    return "".join(parts)
