"""Timing and complete-call checks for synthetic live comparisons. Never persist raw frames."""
import json
import time


def timing_breakdown(row):
    """Separate transport, model and tool timings without treating missing counters as zero."""
    requests = row["requests"]
    calls = row["tool_timings"]

    def total(key):
        values = [request.get(key) for request in requests]
        if values and None not in values:
            return sum(values)

    generation = total("predicted_ms")
    predicted = total("predicted_n")
    drafts = [request for request in requests if request.get("draft_n") is not None
              and request.get("draft_n_accepted") is not None]
    return dict(requests=len(requests), tool_calls=len(calls),
                tool_errors=sum(call["status"] != "returned" for call in calls),
                tool_seconds=round(sum(call["seconds"] for call in calls), 4),
                request_seconds=total("seconds"), prompt_ms=total("prompt_ms"),
                generation_ms=generation, generated_tokens=predicted,
                generation_tokens_per_second=round(1000*predicted/generation, 2)
                    if generation and predicted is not None else None,
                draft_requests=len(drafts),
                drafts=sum(r["draft_n"] for r in drafts) if drafts else None,
                accepted=sum(r["draft_n_accepted"] for r in drafts) if drafts else None)


class RequestClock:
    def __init__(self, now=time.monotonic):
        self.now = now
        self.start = now()
        self.first_delta = self.first_useful = None

    def delta(self, d):
        useful = d.get("content") or d.get("tool_calls")
        if useful or d.get("reasoning_content"):
            elapsed = self.now() - self.start
            if self.first_delta is None:
                self.first_delta = round(elapsed, 4)
            if useful and self.first_useful is None:
                self.first_useful = round(elapsed, 4)

    def finish(self, timings):
        # A missing counter is unknown. Zero is a measurement.
        fields = ("prompt_ms", "predicted_ms", "prompt_n", "cache_n", "predicted_n",
                  "draft_n", "draft_n_accepted")
        return dict(seconds=round(self.now()-self.start, 4), first_delta=self.first_delta,
                    first_useful=self.first_useful, **{k: timings.get(k) for k in fields})


def read_stream(lines, clock):
    """Buffer until the provider finishes. Interrupted writes must never reach MCP."""
    content, reasoning, calls = [], [], {}
    usage, timings = {}, {}
    finish = None
    for line in lines:
        if not line.startswith(b"data:"):
            continue
        if line[5:].strip() == b"[DONE]":
            break
        frame = json.loads(line[5:])
        if frame.get("error"):
            raise ValueError("stream error")
        usage.update(frame.get("usage") or {})
        timings.update(frame.get("timings") or {})
        for ch in frame.get("choices") or []:
            if ch.get("index", 0) != 0:
                raise ValueError("unexpected choice")
            d = ch.get("delta") or {}
            if finish and any(d.get(k) for k in ("content", "tool_calls", "reasoning_content")):
                raise ValueError("output after finish")
            clock.delta(d)
            if d.get("content"):
                content.append(d["content"])
            if d.get("reasoning_content"):
                reasoning.append(d["reasoning_content"])
            for part in d.get("tool_calls") or []:
                i = part.get("index", 0)
                if type(i) is not int or i < 0:
                    raise ValueError("invalid call index")
                slot = calls.setdefault(i, dict(id="", type="function", function=dict(name="", arguments="")))
                if part.get("id"):
                    if slot["id"] and slot["id"] != part["id"]:
                        raise ValueError("conflicting call IDs")
                    slot["id"] = part["id"]
                fn = part.get("function") or {}
                for k in ("name", "arguments"):
                    slot["function"][k] += fn.get(k) or ""
            if ch.get("finish_reason"):
                if finish and finish != ch["finish_reason"]:
                    raise ValueError("conflicting finish reasons")
                finish = ch["finish_reason"]
    else:
        raise ValueError("interrupted stream")
    if not finish:
        raise ValueError("missing finish")
    msg = dict(role="assistant", content="".join(content) or None)
    if calls:
        msg["tool_calls"] = [calls[i] for i in sorted(calls)]
    if reasoning:
        msg["reasoning_content"] = "".join(reasoning)
    return dict(message=msg, finish_reason=finish), usage, timings


def complete_calls(calls, finish, seen):
    """Never dispatch a partial, conflicting or replayed batch in the benchmark."""
    if not isinstance(calls, list) or not calls or finish not in ("stop", "tool_calls"):
        return False
    ids = set()
    for call in calls:
        if not isinstance(call, dict) or not isinstance(call.get("function"), dict):
            return False
        key = call.get("id")
        fn = call["function"]
        if (not isinstance(key, str) or not key.strip() or key in ids or key in seen
                or not isinstance(fn.get("name"), str) or not fn["name"].strip()
                or not isinstance(fn.get("arguments"), str) or not fn["arguments"].strip()):
            return False
        ids.add(key)
    seen.update(ids)
    return True
