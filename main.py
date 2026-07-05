#!/usr/bin/env python3
import sys
import os
from kicad_sch import Schematics
from llm_interface import explain


def print_header():
    print("╔══════════════════════════════════════════╗")
    print("║   KiCad AI Schematic Assistant (PoC)    ║")
    print("╚══════════════════════════════════════════╝")
    print()


def repl_loop(sch: Schematics):
    print("Commands:")
    print("  <question>         - Ask about the circuit")
    print("  /list              - List all components")
    print("  /nets <filter>     - Show nets (optionally filter by ref)")
    print("  /focus <ref>       - Analyze subcircuit around a component")
    print("  /raw               - Show full circuit data as YAML")
    print("  /help              - Show this help")
    print("  /quit              - Exit")
    print()

    while True:
        try:
            line = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not line:
            continue
        if line == "/quit":
            break
        elif line == "/help":
            print("Commands: /list, /nets [filter], /focus <ref>, /raw, /help, /quit")
        elif line == "/list":
            for c in sch.components:
                tag = " (power)" if c["is_power"] else ""
                print(f"  {c['ref']}: {c['value']}{tag}")
        elif line.startswith("/nets"):
            parts = line.split(maxsplit=1)
            filt = parts[1] if len(parts) > 1 else ""
            count = 0
            for n in sch.nets:
                if filt and filt not in n["name"] and not any(filt in c[0] for c in n["connections"]):
                    continue
                conns = ", ".join(f"{c[0]}:{c[1]}" for c in n["connections"])
                print(f"  {n['name']}: [{conns}]")
                count += 1
            print(f"  ({count} nets shown)")
        elif line.startswith("/focus"):
            parts = line.split(maxsplit=1)
            if len(parts) < 2:
                print("Usage: /focus <component_ref>")
                continue
            ref = parts[1].upper()
            refs = {ref}
            for n in sch.nets:
                conn_refs = [c[0] for c in n["connections"]]
                if ref in conn_refs:
                    for c in n["connections"]:
                        refs.add(c[0])
            data = sch.to_yaml(filter_refs=list(refs))
            print(data)
            print()
            resp = explain(data, question="Explain this subcircuit.")
            print(resp)
        elif line == "/raw":
            print(sch.to_yaml())
        else:
            data = sch.to_yaml()
            resp = explain(data, question=line)
            print(resp)


def main():
    if len(sys.argv) < 2:
        print("Usage: python main.py <schematic.kicad_sch> [question]")
        sys.exit(1)

    filepath = sys.argv[1]
    question = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else ""

    print(f"Loading {filepath}...", end=" ", file=sys.stderr)
    sch = Schematics(filepath)
    print(f"done ({len(sch.components)} components, {len(sch.nets)} nets)", file=sys.stderr)

    if question:
        data = sch.to_yaml()
        resp = explain(data, question=question)
        print(resp)
    else:
        print_header()
        data = sch.to_yaml()
        print("=== Circuit Overview ===")
        print(data[:1500])
        print("...")
        print()
        repl_loop(sch)


if __name__ == "__main__":
    main()
