# Contributing

Thank you for helping. This file says how to propose a change and what a change must include. Who
decides is in [GOVERNANCE.md](GOVERNANCE.md).

## Before you start

- Read the [specification overview](spec/README.md) and [AGENTS.md](AGENTS.md): the rules there apply
  to people as well as to agents.
- For a normative change, open an enhancement proposal first ([decisions/](decisions/README.md)). A
  pull request that changes a rule without one will be asked for it.

## What a change includes

A change to a rule is one change across every layer, in the same commit:

1. The method chapter that explains it ([method/](method/)), if the method says something about it.
2. The normative text ([spec/CORE.md](spec/CORE.md) or [spec/RUNTIME.md](spec/RUNTIME.md)) and, if a
   field changes, the [JSON Schema](spec/schema/).
3. The reference checker ([reference/](reference/)).
4. Tests that assert the requirement id ([tests/](tests/)), and at least one that fails if the rule is
   removed.
5. Regenerated conformance vectors: `python3 scripts/export_vectors.py`.
6. The examples, if they no longer pass, and the visual pages, rebuilt with `python3 scripts/build_visual.py`.
7. An entry in [CHANGELOG.md](CHANGELOG.md).

Then run the whole check locally; there is no hosted CI:

```sh
scripts/check.sh
```

## Writing style

- English, plain and short. Name roles, not products, outside adapters and informative examples.
- BCP 14 key words (MUST, SHOULD, MAY) only in normative documents, and only in capitals when meant.
- Claims about effectiveness need a measurement or a citation of the original source; what is not
  measured is written as such.

## Sign-off

Every commit carries a Developer Certificate of Origin sign-off
([developercertificate.org](https://developercertificate.org/)):

```sh
git commit -s
```

By signing off you state that you have the right to submit the contribution under the project's
licences ([GOVERNANCE.md](GOVERNANCE.md#licences)).
