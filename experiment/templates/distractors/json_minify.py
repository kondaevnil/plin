"""Strip whitespace outside string literals from JSON text."""


def minify_json(text):
    output = []
    in_string = False
    escape = False
    for char in text:
        if in_string:
            output.append(char)
            escape = char == "\\" and not escape
            if char == '"' and not escape:
                in_string = False
        elif char == '"':
            output.append(char)
            in_string = True
        elif not char.isspace():
            output.append(char)
    return "".join(output)
