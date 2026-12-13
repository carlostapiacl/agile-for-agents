"""Run the AFA conformance vectors against any implementation, in any language.

    python3 conformance/run.py core    -- COMMAND [ARGS...]   # COMMAND BUNDLE.json
    python3 conformance/run.py runtime -- COMMAND [ARGS...]   # COMMAND BUNDLE.json LOG.jsonl

The implementation is called once per vector with the input files appended to its command line, and
MUST print one JSON object on standard output with `decision` and, unless it accepts or conforms,
`requirement`. A vector passes when both match. Exit status: 0 if every vector passed, 1 otherwise.
Standard library only.

Examples, from the repository root:

    python3 conformance/run.py core -- python3 reference/validate.py
    python3 conformance/run.py runtime -- python3 reference/runtime_check.py
"""
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent


def main(argv):
    if len(argv) < 4 or argv[1] not in ("core", "runtime") or argv[2] != "--":
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        print(__doc__.strip().splitlines()[3], file=sys.stderr)
        return 2
    profile, command = argv[1], argv[3:]
    vectors = json.loads((HERE / profile / "manifest.json").read_text(encoding="utf-8"))

    def check(v):
        files = [str(HERE / profile / f) for f in v["inputs"]]
        proc = subprocess.run(command + files, capture_output=True, text=True)
        try:
            got = json.loads(proc.stdout)
            got = {k: got[k] for k in v["expect"] if k in got}
            for k, want in v["expect"].items():  # an object is compared on the keys the vector names
                if isinstance(want, dict) and isinstance(got.get(k), dict):
                    got[k] = {kk: got[k][kk] for kk in want if kk in got[k]}
        except (ValueError, TypeError):
            got = {"output": proc.stdout.strip()[:200], "stderr": proc.stderr.strip()[-200:]}
        return None if got == v["expect"] else (v["id"], v["expect"], got)

    with ThreadPoolExecutor(max_workers=4) as pool:
        failed = [f for f in pool.map(check, vectors) if f]
    for vid, want, got in failed:
        print(f"FAIL {vid}: expected {want}, got {got}")
    print(f"{profile}: {len(vectors) - len(failed)} of {len(vectors)} vectors passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
