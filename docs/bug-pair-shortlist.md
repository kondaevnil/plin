# Public bug-pair shortlist

Screened BugsInPy revision `11c5f1eea954a42132cfd06bf257766a7963e0fd`. The first candidate is a Python interface mismatch, rather than an extra-argument error.

| Case | Decision | Reason |
| --- | --- | --- |
| Scrapy 19 | First candidate for review | A Python standard library caller uses a request attribute absent from Scrapy's buggy adapter. The repair adds the property in the adapter. |
| Luigi 27 | Exclude from the first run | The patch changes both the signature and calls in the same module. |
| Luigi 12 | Exclude from the first run | The additional parameter supports a caching change. The patch does not demonstrate a preexisting wrong-argument call. |
| pandas 97 | Exclude from the first run | The patch changes both the call and the signature and fixes sorting behavior. |

## Scrapy 19

- [Benchmark metadata](https://github.com/soarsmu/BugsInPy/blob/11c5f1eea954a42132cfd06bf257766a7963e0fd/projects/scrapy/bugs/19/bug.info)
- [Original change](https://github.com/scrapy/scrapy/compare/e328a9b9dfa4fbc79c59ed4f45f757e998301c31...1f743996ff00a7b728d59b93d0967e1eb50072f0)
- [BSD 3-Clause license at buggy revision](https://github.com/scrapy/scrapy/blob/e328a9b9dfa4fbc79c59ed4f45f757e998301c31/LICENSE) and [at fixed revision](https://github.com/scrapy/scrapy/blob/1f743996ff00a7b728d59b93d0967e1eb50072f0/LICENSE). This branch stores revision IDs and a fetch script. Retain upstream notices if distributing source.

Run the focused witness with `python experiment/external/check_scrapy19.py`. On Python 3.12.3 the unchanged `http.cookiejar.is_third_party` caller raised AttributeError for `origin_req_host` with the buggy adapter and returned False for the fixed adapter. The witness loads the upstream class with an in-memory request and a URL-parser stand-in. It makes no HTTP request through the adapter and does not run Scrapy's complete regression suite.

For a near/far quartet, A should contain the unchanged standard-library attribute access and B the Scrapy adapter. Keep the regression test out of the model input. Confirm a pinned static rule on the two source snapshots and resolve how to represent the Python standard library caller with the current full-file importer and token limits. The checked-in Pylint E1121 runner covers a different rule. Independent review, final context construction, and dataset acceptance are still pending.
