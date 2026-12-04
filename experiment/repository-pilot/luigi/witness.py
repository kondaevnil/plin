"""Run the two local correctness witnesses against an extracted Luigi revision."""

import argparse
import json
from pathlib import Path
import sys


def beam_initialization(repaired):
    from luigi.contrib.beam_dataflow import BeamDataflowJobTask, DataflowParamKeys

    attributes = dict.fromkeys(DataflowParamKeys.__abstractmethods__, "test")
    LocalParams = type("LocalParams", (DataflowParamKeys,), attributes)

    class LocalBeamTask(BeamDataflowJobTask):
        dataflow_params = LocalParams()

        def dataflow_executable(self):
            raise AssertionError("The witness only instantiates the task")

    task = LocalBeamTask()
    has_task_id = hasattr(task, "task_id")
    has_param_kwargs = hasattr(task, "param_kwargs")
    if has_task_id != repaired or has_param_kwargs != repaired:
        raise AssertionError("Unexpected inherited task state")
    if repaired and (not task.task_id.startswith("LocalBeamTask_") or task.param_kwargs != {}):
        raise AssertionError("The repaired constructor did not initialize the expected state")
    return {"has_task_id": has_task_id, "has_param_kwargs": has_param_kwargs}


def salesforce_conversion(repaired):
    from luigi.contrib.salesforce import ensure_utf

    try:
        value = ensure_utf("café")
    except NameError as error:
        if repaired or str(error) != "name 'unicode' is not defined":
            raise
        return {"NameError": "unicode"}
    if not repaired or value != b"caf\xc3\xa9":
        raise AssertionError("Unexpected conversion result")
    return {"utf8_hex": value.hex()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source_root", type=Path)
    parser.add_argument("defect", choices=("beam", "salesforce"))
    parser.add_argument("version", choices=("snapshot", "repair"))
    args = parser.parse_args()
    sys.path.insert(0, str(args.source_root.resolve()))

    import luigi

    if Path(luigi.__file__).resolve() != args.source_root.resolve() / "luigi/__init__.py":
        raise AssertionError("Imported Luigi from outside the requested source tree")
    witness = {"beam": beam_initialization, "salesforce": salesforce_conversion}[args.defect]
    result = witness(args.version == "repair")
    print(json.dumps({"defect": args.defect, "version": args.version, **result}, sort_keys=True))


if __name__ == "__main__":
    main()
