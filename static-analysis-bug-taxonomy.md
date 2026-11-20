# Candidate defects for the static-analysis experiment

Scope: Python security vulnerabilities, structural logic errors, and resource-management failures justified from source and standard API contracts. Exclude undocumented business requirements. These are candidate templates, not verified analyzer coverage. Every primary task must reproduce a positive and repaired-negative result with a pinned rule, and pass independent review.

## Selection rule

For the distance experiment, A and B must jointly establish the target defect. Relocate the same B in buggy and clean cases; retain A at its anchor. Prefer changing B to create the clean counterpart. Complete source trees, control flow, and program behavior must remain unchanged by near/far serialization.

Local patterns are useful controls, but are not primary cross-fragment tasks. A tool flagging an API merely because it is potentially dangerous is not evidence that it traced the necessary dependency.

## Security vulnerabilities

| Defect | A / B evidence pair | Clean counterpart | Role |
| --- | --- | --- | --- |
| SQL injection | SQL sink / helper building SQL from request data | Helper returns parameterized query plus bound values; sink correctly handles both | Primary candidate |
| Command injection | Shell sink / helper constructing command from external input | Fixed complete-command allowlist; do not assume quoting is universally sufficient | Primary candidate |
| Path traversal | File operation / helper deriving a path from request input | Helper resolves and enforces containment in the permitted root, including relevant symlink assumptions | Extension |
| Reflected XSS | HTML output sink / untrusted input and escaping helper | Context-appropriate HTML escaping on every relevant path | Extension |
| Unsafe deserialization | Deserializer / helper providing externally controlled bytes | Safe data-only parser or removal of untrusted flow; a locally dangerous API may remain a separate policy warning | Extension |
| SSRF | HTTP request / external URL source and validation helper | Fixed destination mapping or validated destination policy covering the scoped threat model | Extension; network/DNS assumptions must be explicit |
| Code injection | eval/exec / externally controlled code construction | Replace dynamic evaluation with data parsing or a fixed dispatch mapping | Extension |
| Insecure TLS configuration | HTTP/TLS call / remotely defined verification setting | Verified setting enabled | Configuration-flow extension; literal verify=False is local control |
| Weak cryptography for sensitive use | Hash/encryption call / imported algorithm selection and sensitive use | Appropriate algorithm for the specified operation | Extension; distinguish password hashing, encryption, and checksums |
| Hardcoded credential | Literal credential at authentication call | Credential loaded from an appropriate external source | Local control; distinguish genuine credential from example text |
| Insecure temporary-file API | Local temporary-file creation pattern | Secure creation API with correct ownership | Usually local control |

Existing reference families include CodeQL SQL injection, command-line injection, uncontrolled path expressions, reflected XSS, deserialization, SSRF, and code injection. Bandit supplies additional local policy checks. Exact modeling of wrappers and sanitizers must be verified; presence in a catalog does not establish detection of a generated cross-file variant. Sources: [CodeQL security/quality catalog](https://codeql.github.com/codeql-query-help/python/), [Bandit catalog](https://bandit.readthedocs.io/en/latest/plugins/index.html).

## Structural logic errors

| Defect | A / B evidence pair | Clean counterpart | Role |
| --- | --- | --- | --- |
| Wrong call arity or keyword | Call / callee definition | Compatible signature or corrected call | Primary candidate |
| Incompatible overriding method | Base-class call using the declared interface / subclass override | Override accepts the arguments used by the inherited caller | Primary candidate; signature difference alone is insufficient |
| Non-callable called | Call expression / definition or assignment resolving to a non-callable | Resolved value is callable with compatible signature | Extension |
| None dereference on reachable path | Attribute access / helper returning None on a feasible branch | Helper guarantees a suitable object, or caller handles None | Extension; require actual tool support and feasible path |
| Uninitialized local | Use / conditional assignment in the same control-flow graph | Initialization on all paths reaching the use | Usually intraprocedural; do not split or reorder statements |
| Incompatible tuple unpacking | Unpacking / helper return with incompatible fixed shape | Compatible return shape on all relevant paths | Extension; standard language rule, not undocumented schema intent |
| Return value of a procedure used | Value use / callee returning only None | Caller stops treating it as a useful value, or callee returns the required object | Extension; mere assignment of None is not itself a defect |
| Missing superclass initialization | Attribute use / subclass constructor omitting required base initialization | Constructor initializes required base state | Extension; demonstrate actual invalid state |
| Exception suppressed by return in finally | finally return / earlier exception or return path | Cleanup without overriding the exception or result | Local/control-flow extension |
| Unreachable exception handler | Handler / earlier handler subsuming its exception type | Correct handler ordering | Usually local control |
| Duplicate dict key or identical operands | Literal or comparison | Distinct intended entries/operands | Local rule control; some cases are harmless, so review impact |

Ground candidates in documented correctness queries rather than style rules. Sources: [wrong call arguments](https://codeql.github.com/codeql-query-help/python/py-call-wrong-arguments/), [override mismatch](https://codeql.github.com/codeql-query-help/python/py-inheritance-incorrect-overridden-signature/), [uninitialized local](https://codeql.github.com/codeql-query-help/python/py-uninitialized-local-variable/), [exit from finally](https://codeql.github.com/codeql-query-help/python/py-exit-from-finally/).

## Resource-management failures

| Defect | A / B evidence pair | Clean counterpart | Role |
| --- | --- | --- | --- |
| File leak on exception path | Acquisition/caller / helper raising before an unprotected close | Guaranteed finally/context-manager cleanup | Primary candidate; verify cross-procedure support |
| File leak on early return | Acquisition/caller / helper returning without closing on one branch | Every relevant exit discharges ownership | Primary candidate; verify cross-procedure support |
| Use after explicit file close | File read/write / helper closing the same aliased file | Helper keeps file open until caller finishes | Extension; require pinned checker |
| Socket/connection leak | Acquisition / ownership and missing close in helper | Guaranteed close under actual API contract | Extension; not automatically covered by a file checker |
| Lock acquired without guaranteed release | Acquisition / helper exit and cleanup paths | try/finally or appropriate context manager | Extension; static path defect, not a race experiment |
| Transaction left open | Begin / helper exit lacking commit or rollback | All owned transaction paths terminate correctly | Extension; framework-specific rule/model needed |
| Async coroutine never awaited | Async call / async callee definition and use | Await or explicitly managed task with correct lifecycle | Extension; require supported static checker |
| Network request without timeout | Request / configuration providing no finite timeout | Valid finite timeout under the client's API | Local policy control unless configuration evidence is remote |

Do not import C/C++ double-free or raw-pointer use-after-free labels into ordinary Python. Repeated close() is not automatically erroneous: inspect the resource API. Missing with is not sufficient to prove a leak when try/finally or ownership transfer is correct. Python garbage collection does not establish timely cleanup across implementations and execution paths.

CodeQL documents a [file-not-always-closed query](https://codeql.github.com/codeql-query-help/python/py-file-not-closed/). Broader socket, lock, transaction, and async cases require separate checker verification before inclusion. Bandit's [request-without-timeout rule](https://bandit.readthedocs.io/en/latest/plugins/index.html) is a policy check, not proof that a request hangs.

## Initial allocation and expansion

- Smoke: SQL injection, wrong call arguments, file leak; one task each.
- Pilot: SQL injection, command injection, wrong arguments, incompatible override, exception-path file leak, early-return file leak; five tasks each.
- Main: keep the six verified families, add independent templates and source diversity, and use power simulation to finalize count.
- Separate controls: local TLS disablement, hardcoded credentials, and local structural errors, with matched irrelevant-block relocation.
- Broader taxonomy: select only after coverage verification; register new families before main inference and revise power/allocation accordingly.

For each accepted template, publish a coverage row: category, family, source revision, analyzer/version, rule ID, positive result, repaired-negative result, dataflow/control-flow evidence, reviewer decision, and limitations. Do not mark any row verified until the analyzer has actually been run.
