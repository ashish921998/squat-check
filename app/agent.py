"""The embedded agent: Claude writes the words a lifter reads, from the findings and the skill.

The model never decides a verdict, a number or a citation. Its text is checked: it must cover exactly
the findings it was given, every number must come from that finding, and every page must be one of
that criterion's sources. Text that fails the check is replaced by the skill's own text and the
rejection is recorded.
"""
import json
import re

import anthropic

MODEL = "claude-opus-5-5"
EFFORT = "medium"
PRICE_PER_MTOK = {"input": 4.00, "output": 20.00, "cache_read": 0.20, "cache_write": 5.00}   # claude-opus-5-5, USD; cache reads are 0.05x input on this model

SCHEMA = {
    "type": "object",
    "properties": {
        "summary": {"type": "string"},
        "next_steps": {"type": "array", "items": {"type": "string"}},
        "findings": {"type": "array", "items": {
            "type": "object",
            "properties": {"rep": {"type": "integer"}, "criterion_id": {"type": "string"},
                           "explanation": {"type": "string"}, "feedback": {"type": "string"}},
            "required": ["rep", "criterion_id", "explanation", "feedback"],
            "additionalProperties": False}},
    },
    "required": ["summary", "next_steps", "findings"],
    "additionalProperties": False,
}

NUMBER = re.compile(r"(?<![\w.])[-+−]?\d+(?:\.\d+)?")
PAGES = re.compile(r"\b(?:pp?\.|pages?)\s*((?:\d+\s*(?:,|and|&|–|-)?\s*)+)", re.I)
OVERCLAIM = re.compile(r"\bonly says\b|\bas you did\b", re.I)   # claims live reviews found going beyond the evidence (D36)


def _payload(f):
    m = f["measurement"]
    out = {"rep": f["rep"], "criterion_id": f["criterion_id"], "title": f["title"], "verdict": f["verdict"],
           "reason": f["reason"], "time_s": f["t"], "rule": f["rule"],
           "source_pages": sorted({s["page"] for s in f["sources"]}), "draft_explanation": f["explanation"],
           "draft_feedback": f["feedback"]}
    if m.get("value") is not None:
        out["measurement"] = {"value": m["value"], "plus_minus": m["u"], "unit": f["unit"],
                              "low": round(m["value"] - m["u"], 3), "high": round(m["value"] + m["u"], 3),
                              "uncertainty_parts": m["components"],
                              "points_used": {p["point"]: p["status"] for p in m["inputs"]}}
        if "direction" in m["extra"]:
            out["measurement"]["direction"] = m["extra"]["direction"]
    else:
        out["measurement"] = {"not_measured": m["message"]}
    return out


def _numbers(text):
    """Numbers written in text, excluding page references."""
    text = PAGES.sub(" ", text)
    return [float(x.replace("−", "-")) for x in NUMBER.findall(text)]


def _pages(text):
    return {int(n) for g in PAGES.findall(text) for n in re.findall(r"\d+", g)}


def _allowed_numbers(obj):
    found = set()
    if isinstance(obj, dict):
        for v in obj.values():
            found |= _allowed_numbers(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            found |= _allowed_numbers(v)
    elif isinstance(obj, (int, float)) and not isinstance(obj, bool):
        found.add(float(obj))
    elif isinstance(obj, str):
        found |= {float(x.replace("−", "-")) for x in NUMBER.findall(obj)}
    return found


def _number_ok(x, allowed):
    """x may be any allowed number written at its own precision, with or without the sign."""
    s = repr(x)
    digits = len(s.split(".")[1]) if "." in s and not s.endswith(".0") else 0
    return any(abs(round(a, digits) - x) < 1e-9 or abs(round(abs(a), digits) - abs(x)) < 1e-9 for a in allowed)


def check_text(text, allowed_numbers, allowed_pages):
    """Problems with a piece of agent text, or an empty list."""
    bad_num = [x for x in _numbers(text) if not _number_ok(x, allowed_numbers)]
    bad_pages = sorted(_pages(text) - set(allowed_pages))
    problems = []
    if bad_num:
        problems.append(f"numbers not in the evidence: {bad_num}")
    if bad_pages:
        problems.append(f"pages not cited by this criterion: {bad_pages}")
    overclaims = sorted({m.group(0).lower() for m in OVERCLAIM.finditer(text)})
    if overclaims:
        problems.append(f"claims more than the evidence: {overclaims}")
    return problems


def explain(result, skill):
    """Ask the agent for the words. Returns (summary, per-finding texts, report). Never raises for API trouble."""
    findings = result["findings"]
    criteria = {c["id"]: c for c in skill["criteria"]}
    payload = {
        "view": result["view"],
        "reps": [{k: r[k] for k in ("index", "t_start", "t_bottom", "t_end", "complete", "trackable", "issues")} for r in result["reps"]],
        "counts": result["counts"],
        "findings": [_payload(f) for f in findings],
    }
    system = [{"type": "text", "text": f"{skill['_instructions']}\n\n## criteria.yaml\n\n```yaml\n{skill['_text']}\n```",
               "cache_control": {"type": "ephemeral"}}]
    user = ("Here are the app's findings for one uploaded squat video, as JSON. Following the skill's instructions, "
            "write a short overall summary (2-4 sentences), up to 4 next steps, and for every finding an explanation "
            "(what was measured and what the verdict means, 1-3 sentences) and feedback (what to do next, 1-2 sentences). "
            "Return one entry per finding, with the same rep and criterion_id. Use only numbers that appear in that "
            "finding, keep its units (no conversion to cm or inches), and cite only its source_pages as p.N.\n\n"
            + json.dumps(payload, indent=1))
    report = {"used": False, "model": MODEL, "effort": EFFORT, "error": None, "rejected": [], "usage": None, "cost_usd": None}
    try:
        client = anthropic.Anthropic()
        with client.messages.stream(model=MODEL, max_tokens=32000, system=system,
                                    messages=[{"role": "user", "content": user}],
                                    output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": SCHEMA}}) as stream:
            msg = stream.get_final_message()
    except TypeError as e:          # the SDK raises TypeError when no API key or login is configured
        if "authentication" not in str(e):
            raise
        report["error"] = "No Anthropic credentials are configured (sign in with ant auth login, or set ANTHROPIC_API_KEY), so the skill's own text is shown."
        return None, {}, report
    except (anthropic.CredentialsError, anthropic.WorkloadIdentityError):   # an ant auth login sign-in that ran out or was refused
        report["error"] = "The Anthropic sign-in could not be used, so the skill's own text is shown. If it has run out, sign in again with ant auth login."
        return None, {}, report
    except anthropic.AuthenticationError:
        report["error"] = "The Anthropic sign-in or API key was rejected, so the skill's own text is shown."
        return None, {}, report
    except anthropic.APIConnectionError:
        report["error"] = "Could not reach the Anthropic API, so the skill's own text is shown."
        return None, {}, report
    except anthropic.APIError as e:
        report["error"] = f"The Anthropic API returned an error ({getattr(e, 'status_code', '')} {e.__class__.__name__}), so the skill's own text is shown."
        return None, {}, report

    u = msg.usage
    report["usage"] = {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
                       "cache_read_input_tokens": getattr(u, "cache_read_input_tokens", 0) or 0,
                       "cache_creation_input_tokens": getattr(u, "cache_creation_input_tokens", 0) or 0}
    ru = report["usage"]
    report["cost_usd"] = round((ru["input_tokens"] * PRICE_PER_MTOK["input"] + ru["output_tokens"] * PRICE_PER_MTOK["output"]
                                + ru["cache_read_input_tokens"] * PRICE_PER_MTOK["cache_read"]
                                + ru["cache_creation_input_tokens"] * PRICE_PER_MTOK["cache_write"]) / 1e6, 4)
    if msg.stop_reason != "end_turn":
        report["error"] = f"The agent stopped early ({msg.stop_reason}), so the skill's own text is shown."
        return None, {}, report
    try:
        data = json.loads(next(b.text for b in msg.content if b.type == "text"))
    except (StopIteration, json.JSONDecodeError):
        report["error"] = "The agent's reply was not valid JSON, so the skill's own text is shown."
        return None, {}, report

    report["used"] = True
    wanted = {(f["rep"], f["criterion_id"]): f for f in findings}
    texts, seen = {}, set()
    for item in data["findings"]:
        key = (item["rep"], item["criterion_id"])
        if key not in wanted or key in seen:
            report["rejected"].append({"rep": item["rep"], "criterion_id": item["criterion_id"], "problems": ["not one of the findings, or repeated"]})
            continue
        seen.add(key)
        f = wanted[key]
        allowed = _allowed_numbers(_payload(f)) | _allowed_numbers(criteria[f["criterion_id"]]) | {float(len(result["reps"]))}
        pages = {s["page"] for s in f["sources"]}
        problems = check_text(item["explanation"] + " " + item["feedback"], allowed, pages)
        if problems:
            report["rejected"].append({"rep": item["rep"], "criterion_id": item["criterion_id"], "problems": problems})
        else:
            texts[key] = {"explanation": item["explanation"], "feedback": item["feedback"]}
    for key in wanted.keys() - seen:
        report["rejected"].append({"rep": key[0], "criterion_id": key[1], "problems": ["missing from the agent's reply"]})

    all_numbers = _allowed_numbers(payload) | _allowed_numbers([c for c in skill["criteria"]])
    all_pages = {s["page"] for c in skill["criteria"] for s in c["source"]}
    summary = {"text": data["summary"], "next_steps": data["next_steps"][:4], "text_source": "agent"}
    problems = check_text(summary["text"] + " " + " ".join(summary["next_steps"]), all_numbers, all_pages)
    if problems:
        report["rejected"].append({"rep": None, "criterion_id": "summary", "problems": problems})
        summary = None
    return summary, texts, report
