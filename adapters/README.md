# Adapter pieces

Ready-to-use pieces for running AFA on the Agentic AI Foundation stack, defined by the
[AAIF binding](../spec/bindings/AAIF.md), which lists them. Local tests
([tests/test_bindings.py](../tests/test_bindings.py)) check their format and what they must not
carry (hidden information in an assignment, tools producers must not get); none has been run against
a real runtime yet.

| Piece | Standard | What it is |
|---|---|---|
| [skills/afa-planner](skills/afa-planner/SKILL.md), [skills/afa-producer](skills/afa-producer/SKILL.md), [skills/afa-verifier](skills/afa-verifier/SKILL.md) | [Agent Skills](https://agentskills.io/specification) | Instructions for each agent role |
| [agents_md.py](agents_md.py) | [AGENTS.md](https://agents.md/) | Renders a work unit's assignment as an AGENTS.md section, with nothing hidden in it |
| [mcp/producer-tools.json](mcp/producer-tools.json) | [MCP 2026-07-28](https://modelcontextprotocol.io/specification) | The three tools a control plane offers producers, with input and output schemas |

```sh
python3 adapters/agents_md.py spec/examples/medium-risk-waiver.json W2 2
```

Licence: [Apache-2.0](../LICENSE).
