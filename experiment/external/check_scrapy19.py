"""Check the Scrapy 19 interface mismatch locally without installing Scrapy."""

import ast
from http.cookiejar import is_third_party
from types import SimpleNamespace
from urllib.parse import urlparse
from urllib.request import urlopen


REVISIONS = {
    "buggy": "e328a9b9dfa4fbc79c59ed4f45f757e998301c31",
    "fixed": "1f743996ff00a7b728d59b93d0967e1eb50072f0",
}


def check(label, revision):
    url = f"https://raw.githubusercontent.com/scrapy/scrapy/{revision}/scrapy/http/cookies.py"
    with urlopen(url, timeout=30) as response:
        tree = ast.parse(response.read(), filename=url)
    wrapper = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "WrappedRequest")
    scope = {"urlparse_cached": lambda request: urlparse(request.url)}
    exec(compile(ast.Module(body=[wrapper], type_ignores=[]), url, "exec"), scope)
    request = scope["WrappedRequest"](SimpleNamespace(url="https://example.com/", meta={}))
    try:
        third_party = is_third_party(request)
    except AttributeError as exc:
        if label != "buggy" or exc.name != "origin_req_host":
            raise
        print(f"{label} {revision}: missing origin_req_host attribute")
        return
    if label != "fixed" or third_party is not False:
        raise AssertionError(f"Unexpected {label} result: {third_party}")
    print(f"{label} {revision}: {third_party}")


if __name__ == "__main__":
    for label, revision in REVISIONS.items():
        check(label, revision)
