# SchemAI

AI-powered schematic analysis for KiCad. Parses `.kicad_sch` files into a structured circuit graph and uses an LLM to explain, debug, and answer questions about your designs.

## Quick start

```bash
# Quick start with auto-server
./start.sh board.kicad_sch
./start.sh board.kicad_sch "Explain the power supply"

# Or manually
python3 main.py board.kicad_sch
python3 main.py board.kicad_sch "Explain the power supply"
```

## How it works

```
.kicad_sch file
      ↓
  S-expr parser
      ↓
  Component + net extraction
      ↓
  Circuit graph (YAML)
      ↓
  LLM (opencode / ollama / API)
      ↓
  Explanation
```

No image recognition — the schematic is parsed structurally and sent as a connectivity graph. This is more accurate than vision-based approaches.

## Commands

| Command | Description |
|---|---|
| `<question>` | Ask about the circuit |
| `/list` | List all components |
| `/nets <filter>` | Show nets, optionally filter by ref |
| `/focus <ref>` | Analyze subcircuit around a component |
| `/raw` | Dump full circuit data |
| `/quit` | Exit |

## Performance tip

For fastest responses, start the opencode server in a separate terminal:

```bash
opencode serve --port 4096
```

SchemAI will detect it and use the API directly, avoiding cold starts on each question.

The `start.sh` script does this automatically — starts the server if not running, runs SchemAI, then stops the server on exit.

## Project structure

```
SchemAI/
├── sexpr_parser.py     # S-expression parser (pyparsing)
├── kicad_sch.py        # KiCad schematic parser
├── llm_interface.py    # LLM backend (opencode)
├── main.py             # CLI entry point
├── start.sh            # Startup script (server + CLI)
├── .gitignore
└── README.md
```

## Requirements

- Python 3.10+
- [opencode](https://opencode.ai) (recommended) or ollama / OpenAI / Anthropic
- pyparsing

## License

MIT
