"""Strip whitespace outside string literals from JSON text."""


def minify_json(text):
    output = []
    in_string = False
    escape = False
    for char in text:
        if in_string:
            output.append(char)
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
        elif char == '"':
            output.append(char)
            in_string = True
        elif char not in " \t\r\n":
            output.append(char)
    return "".join(output)
