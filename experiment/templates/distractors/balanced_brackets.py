"""Bracket nesting checker for four bracket kinds."""

PAIRS = {"(": ")", "[": "]", "{": "}", "<": ">"}
CLOSERS = {")": "(", "]": "[", "}": "{", ">": "<"}


def is_balanced(text):
    stack = []
    for char in text:
        if char in PAIRS:
            stack.append(char)
        elif char in CLOSERS:
            if not stack or stack.pop() != CLOSERS[char]:
                return False
    return not stack
