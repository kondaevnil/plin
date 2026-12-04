"""Run selected benign correctness witnesses against an extracted Toolz revision."""

import argparse
import json

from toolz import get_in, join


def check_join():
    def identity(value):
        return value

    return list(join(identity, [1], identity, [2], right_default=None))


def check_get_in():
    return get_in(["record", "value"], {"record": {"value": 5}})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("defect", choices=("join", "get-in"))
    parser.add_argument("version", choices=("snapshot", "repair"))
    args = parser.parse_args()
    function, expected, missing = {
        "join": (check_join, [(1, None)], "iteritems"),
        "get-in": (check_get_in, 5, "reduce"),
    }[args.defect]
    try:
        result = function()
    except NameError as error:
        if args.version != "snapshot" or error.name != missing:
            raise
        print(json.dumps({"defect": args.defect, "version": args.version, "NameError": error.name}))
        return
    if args.version != "repair" or result != expected:
        raise AssertionError(f"Unexpected result: {result!r}")
    print(json.dumps({"defect": args.defect, "version": args.version, "result": result}))


if __name__ == "__main__":
    main()
