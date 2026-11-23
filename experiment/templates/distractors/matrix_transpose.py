"""Transposition and helper arithmetic for small matrices."""


def transpose(matrix):
    if not matrix:
        return []
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise ValueError("Ragged matrix")
    return [[row[column] for row in matrix] for column in range(width)]
