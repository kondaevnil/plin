"""Run-length encoding for repeated character runs."""


def encode_runs(text):
    runs = []
    for char in text:
        if runs and runs[-1][0] == char:
            runs[-1][1] += 1
        else:
            runs.append([char, 1])
    return "".join(f"{char}{count if count > 1 else ''}" for char, count in runs)
