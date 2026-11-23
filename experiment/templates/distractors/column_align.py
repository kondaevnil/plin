"""Align text columns for simple tabular reports."""


def align_columns(rows):
    rows = [tuple(map(str, row)) for row in rows]
    width = max((len(row) for row in rows), default=0)
    widths = [max(len(row[column]) for row in rows if column < len(row))
              for column in range(width)]
    return ["  ".join(cell.ljust(widths[column])
                      for column, cell in enumerate(row)) for row in rows]
