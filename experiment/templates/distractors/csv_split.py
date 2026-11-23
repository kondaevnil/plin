"""Split a single CSV line respecting quoted commas."""


def split_csv_line(line):
    fields = []
    current = []
    quoted = False
    for char in line:
        if char == '"':
            quoted = not quoted
        elif char == "," and not quoted:
            fields.append("".join(current))
            current = []
        else:
            current.append(char)
    fields.append("".join(current))
    return fields
