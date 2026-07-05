from sexpr_parser import parse as parse_sexpr


def _find_all(tree, name):
    results = []
    if isinstance(tree, list) and len(tree) > 0:
        if tree[0] == name:
            results.append(tree)
        for item in tree:
            results.extend(_find_all(item, name))
    return results


def _find_first(tree, name):
    if isinstance(tree, list) and len(tree) > 0:
        if tree[0] == name:
            return tree
        for item in tree:
            result = _find_first(item, name)
            if result:
                return result
    return None


def _get_prop(symbol, name):
    for prop in symbol:
        if isinstance(prop, list) and len(prop) >= 3 and prop[0] == "property" and prop[1] == name:
            return prop[2]
    return None


def _get_at(item):
    for entry in item:
        if isinstance(entry, list) and entry[0] == "at":
            _, x, y, *_ = entry
            rot = _[0] if _ else 0
            return float(x), float(y), float(rot)
    return 0, 0, 0


class Schematics:
    def __init__(self, filepath: str):
        with open(filepath) as f:
            raw = parse_sexpr(f.read())
        self.tree = raw[0] if raw else []

        self.lib_pins = {}
        self._parse_lib_symbols()

        self.components = []
        self.wires = []
        self.labels = []
        self.junctions = set()
        self._parse_placed_symbols()
        self._parse_wires()
        self._parse_labels()
        self._parse_junctions()

        self.nets = self._build_nets()

    def _parse_lib_symbols(self):
        lib_symbols = _find_first(self.tree, "lib_symbols")
        if not lib_symbols:
            return
        for entry in lib_symbols[1:]:
            if isinstance(entry, list) and entry[0] == "symbol":
                self._parse_lib_symbol(entry)

    def _parse_lib_symbol(self, entry):
        lib_id = entry[1]
        pins = {}
        for sub in entry:
            if isinstance(sub, list) and sub[0] == "symbol":
                for item in sub:
                    if isinstance(item, list) and item[0] == "pin":
                        pin_type, pin_style = item[1], item[2]
                        pin_at = _get_at(item)
                        pin_number = _get_pin_number(item)
                        pin_name = _get_pin_name(item)
                        if pin_number is not None:
                            pins[pin_number] = {
                                "x": pin_at[0],
                                "y": pin_at[1],
                                "rot": pin_at[2],
                                "type": pin_type,
                                "name": pin_name,
                            }
        self.lib_pins[lib_id] = pins

    def _parse_placed_symbols(self):
        for entry in _find_all(self.tree, "symbol"):
            if not isinstance(entry, list) or len(entry) < 2:
                continue
            lib_id = _find_first(entry, "lib_id")
            if lib_id is None:
                continue
            lib_id = lib_id[1]
            ref = _get_prop(entry, "Reference") or "?"
            value = _get_prop(entry, "Value") or ""
            at = _get_at(entry)

            pin_list = []
            for item in entry:
                if isinstance(item, list) and item[0] == "pin":
                    pin_list.append(item[1])

            is_power = False
            for sub in entry:
                if isinstance(sub, list) and sub[0] == "power":
                    is_power = True

            comp = {
                "ref": ref,
                "value": value,
                "lib_id": lib_id,
                "at": at,
                "pins": pin_list,
                "is_power": is_power,
            }
            self.components.append(comp)

    def _parse_wires(self):
        for entry in _find_all(self.tree, "wire"):
            pts = _find_first(entry, "pts")
            if pts:
                coords = []
                for pt in pts[1:]:
                    if isinstance(pt, list) and pt[0] == "xy":
                        coords.append((float(pt[1]), float(pt[2])))
                if len(coords) >= 2:
                    for i in range(len(coords) - 1):
                        self.wires.append((coords[i], coords[i + 1]))

    def _parse_labels(self):
        for name in ("label", "global_label", "hier_label"):
            for entry in _find_all(self.tree, name):
                text = entry[1] if len(entry) > 1 else ""
                at = _get_at(entry)
                self.labels.append({
                    "text": text,
                    "at": at,
                    "type": name,
                })

    def _parse_junctions(self):
        for entry in _find_all(self.tree, "junction"):
            at = _get_at(entry)
            self.junctions.add((round(at[0], 4), round(at[1], 4)))

    def _build_nets(self):
        points = {}

        def add_point(x, y, key, val):
            k = (round(x, 4), round(y, 4))
            if k not in points:
                points[k] = {"wires": [], "labels": [], "components": []}
            points[k][key].append(val)

        for w in self.wires:
            (x1, y1), (x2, y2) = w
            add_point(x1, y1, "wires", (x2, y2))
            add_point(x2, y2, "wires", (x1, y1))

        for lbl in self.labels:
            add_point(lbl["at"][0], lbl["at"][1], "labels", lbl["text"])

        for comp in self.components:
            lib_pins = self.lib_pins.get(comp["lib_id"], {})
            cx, cy, crot = comp["at"]
            for pin_num in comp["pins"]:
                pin_def = lib_pins.get(pin_num, {})
                px = pin_def.get("x", 0)
                py = pin_def.get("y", 0)
                abs_x = cx + px
                abs_y = cy + py
                add_point(abs_x, abs_y, "components", (comp["ref"], pin_num))

        import math
        all_coords = list(points.keys())
        adj = {c: set() for c in all_coords}
        for c in all_coords:
            for wx, wy in points[c]["wires"]:
                other = (round(wx, 4), round(wy, 4))
                if other in adj:
                    adj[c].add(other)

        visited = set()
        net_groups = []
        for c in all_coords:
            if c not in visited:
                group = set()
                stack = [c]
                while stack:
                    cur = stack.pop()
                    if cur in visited:
                        continue
                    visited.add(cur)
                    group.add(cur)
                    for nxt in adj[cur]:
                        if nxt not in visited:
                            stack.append(nxt)
                net_groups.append(group)

        nets = []
        for group in net_groups:
            name = None
            comps = []
            for c in group:
                for lbl in points[c]["labels"]:
                    name = lbl
                for cref, cpin in points[c]["components"]:
                    comps.append((cref, cpin))
            if not name:
                if comps:
                    name = "net_" + "_".join(sorted(set(c[0] for c in comps)))
                else:
                    continue
            nets.append({
                "name": name,
                "connections": sorted(set(comps)),
            })

        return nets

    def to_text(self):
        lines = ["Components:"]
        for c in self.components:
            if c["is_power"]:
                lines.append(f"  {c['ref']}: {c['value']} (power)")
            else:
                lib = c["lib_id"] or "?"
                lines.append(f"  {c['ref']}: {c['value']} ({lib})  pins={c['pins']}")

        lines.append("")
        lines.append("Nets:")
        for net in self.nets:
            comp_str = ", ".join(f"{c[0]}:{c[1]}" for c in net["connections"])
            lines.append(f"  {net['name']}: {comp_str}")

        return "\n".join(lines)

    def to_yaml(self, filter_refs=None):
        if filter_refs:
            filter_set = set(filter_refs)
            relevant_nets = [
                n for n in self.nets
                if any(c[0] in filter_set for c in n["connections"])
            ]
            relevant_refs = set()
            for n in relevant_nets:
                for c in n["connections"]:
                    relevant_refs.add(c[0])
        else:
            relevant_nets = self.nets
            relevant_refs = {c["ref"] for c in self.components}

        lines = ["components:"]
        for c in self.components:
            if c["ref"] not in relevant_refs:
                continue
            if c["is_power"]:
                lines.append(f"  {c['ref']}:")
                lines.append(f"    value: {c['value']}")
                lines.append(f"    type: power")
            else:
                lines.append(f"  {c['ref']}:")
                lines.append(f"    value: {c['value']}")
                lib_pins = self.lib_pins.get(c["lib_id"], {})
                pin_info = {}
                for pn in c["pins"]:
                    pd = lib_pins.get(pn, {})
                    pin_info[pn] = pd.get("name", "")
                lines.append(f"    pins: {pin_info}")

        lines.append("")
        lines.append("nets:")
        for net in relevant_nets:
            comp_str = ", ".join(f"{c[0]}:{c[1]}" for c in net["connections"])
            lines.append(f"  {net['name']}:")
            lines.append(f"    connections: [{comp_str}]")

        return "\n".join(lines)


def _get_pin_number(item):
    for sub in item:
        if isinstance(sub, list) and sub[0] == "number":
            return sub[1]
    return None


def _get_pin_name(item):
    for sub in item:
        if isinstance(sub, list) and sub[0] == "name":
            if len(sub) > 1:
                return sub[1]
    return ""
