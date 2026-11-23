"""Luhn checksum validation for numeric identifiers."""

DOUBLING_OFFSETS = {0: 0, 1: 2, 2: 4, 3: 6, 4: 8, 5: 1, 6: 3, 7: 5, 8: 7, 9: 9}


def checksum(digits):
    total = 0
    for position, digit in enumerate(reversed(digits)):
        if position % 2 == 1:
            digit = DOUBLING_OFFSETS[digit]
        total += digit
    return total % 10
