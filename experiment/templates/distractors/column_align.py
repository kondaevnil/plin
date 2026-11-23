"""Align text columns for simple tabular reports."""


def align_columns(rows):
    width = max(len(row) for row in rows)
    widths = [max(len(str(row[column])) for row in rows)
              for column in range(width)]
    return ["  ".join(str(cell).ljust(widths[column])
                      for column, cell in enumerate(row)) for row in rows]
