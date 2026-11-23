"""Grade multiple-choice answers against a key."""


def grade(answers, key):
    if set(answers) != set(key):
        raise ValueError("Answer and key questions differ")
    correct = [question for question, given in answers.items() if key[question] == given]
    return {"score": len(correct), "missed": sorted(set(key) - set(correct))}
