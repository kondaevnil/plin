"""Classical letter-shift cipher for teaching examples."""


def shift_text(text, amount):
    shifted = []
    for char in text:
        if "a" <= char <= "z":
            shifted.append(chr((ord(char) - ord("a") + amount) % 26 + ord("a")))
        elif "A" <= char <= "Z":
            shifted.append(chr((ord(char) - ord("A") + amount) % 26 + ord("A")))
        else:
            shifted.append(char)
    return "".join(shifted)
