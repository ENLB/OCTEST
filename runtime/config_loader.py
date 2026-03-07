import json
from typing import Any, List, Tuple


def _parse_scalar(value: str) -> Any:
    value = value.strip()
    if value in {"", "null", "~"}:
        return None
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        return value[1:-1]
    try:
        if "." in value:
            return float(value)
        return int(value)
    except ValueError:
        return value


def _next_significant(lines: List[str], start: int) -> Tuple[int, str]:
    i = start
    while i < len(lines):
        line = lines[i].rstrip("\n")
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            return i, line
        i += 1
    return -1, ""


def _parse_block(lines: List[str], start: int, indent: int):
    idx, probe = _next_significant(lines, start)
    if idx == -1:
        return {}, len(lines)
    is_list = probe.lstrip().startswith("-")
    container = [] if is_list else {}

    i = start
    while True:
        i, line = _next_significant(lines, i)
        if i == -1:
            return container, len(lines)
        current_indent = len(line) - len(line.lstrip(" "))
        if current_indent < indent:
            return container, i
        if current_indent > indent:
            # malformed for this simple parser; let parent consume later
            return container, i

        stripped = line.strip()
        if isinstance(container, list):
            if not stripped.startswith("-"):
                return container, i
            item_text = stripped[1:].strip()
            if not item_text:
                child, nxt = _parse_block(lines, i + 1, indent + 2)
                container.append(child)
                i = nxt
                continue
            if ":" in item_text:
                key, rest = item_text.split(":", 1)
                key = key.strip()
                rest = rest.strip()
                entry = {}
                if rest:
                    entry[key] = _parse_scalar(rest)
                    j = i + 1
                    while True:
                        j2, line2 = _next_significant(lines, j)
                        if j2 == -1:
                            container.append(entry)
                            return container, len(lines)
                        ind2 = len(line2) - len(line2.lstrip(" "))
                        if ind2 <= indent:
                            break
                        if ind2 != indent + 2:
                            break
                        s2 = line2.strip()
                        if s2.startswith("-"):
                            break
                        if ":" in s2:
                            k2, r2 = s2.split(":", 1)
                            k2, r2 = k2.strip(), r2.strip()
                            if r2:
                                entry[k2] = _parse_scalar(r2)
                                j = j2 + 1
                            else:
                                child, nxt = _parse_block(lines, j2 + 1, ind2 + 2)
                                entry[k2] = child
                                j = nxt
                        else:
                            j = j2 + 1
                    container.append(entry)
                    i = j
                    continue
                child, nxt = _parse_block(lines, i + 1, indent + 2)
                entry[key] = child
                container.append(entry)
                i = nxt
                continue
            container.append(_parse_scalar(item_text))
            i += 1
            continue

        # dict
        if stripped.startswith("-"):
            return container, i
        if ":" not in stripped:
            i += 1
            continue
        key, rest = stripped.split(":", 1)
        key = key.strip()
        rest = rest.strip()
        if rest:
            container[key] = _parse_scalar(rest)
            i += 1
            continue
        child, nxt = _parse_block(lines, i + 1, indent + 2)
        container[key] = child
        i = nxt


def _simple_yaml_load(raw: str):
    lines = raw.splitlines()
    obj, _ = _parse_block(lines, 0, 0)
    return obj or {}


def load_structured_text(path: str):
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()

    try:
        import yaml  # type: ignore

        return yaml.safe_load(raw) or {}
    except Exception:
        try:
            return json.loads(raw or "{}")
        except json.JSONDecodeError:
            return _simple_yaml_load(raw)
