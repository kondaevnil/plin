# Changelog

## OpenAI pilot replication

- Source acceptance now requires pinned static-analyzer switches, local runtime witnesses, and a hash-bound automated audit from a separate model. No human approvals are recorded for this run.
- Witnesses for the security fixtures check data and argument handling at stubbed boundaries. The SQL fixture closes its connection on both sides. Source review identified and prompted fixes to four shared distractor modules.
- The OpenAI models use identical non-reasoning generation settings with provider-default temperature and verbosity. Calibration and continuation share one request journal.
- Outcome scoring retains the original mechanical definitions. Per-family inference reports Holm-adjusted exact paired tests and 95% bootstrap intervals.
