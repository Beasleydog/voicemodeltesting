import json
import re
import statistics
from collections import Counter
from pathlib import Path


ROOT = Path(r"C:/Users/beasl/.stuff/school/claws/newvoicemodel/claws_intent_model")
DATA = ROOT / "data"
INTENTS_DIR = DATA / "intents"


def tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def opening_ngram(text: str, n: int = 3) -> str:
    t = tokens(text)
    return " ".join(t[:n]) if t else ""


def extract_keywords(intent: str) -> set[str]:
    name = intent
    if name.endswith("_eva1"):
        name = name[: -len("_eva1")]
    elif name.endswith("_eva2"):
        name = name[: -len("_eva2")]
    if name.startswith("get_"):
        name = name[4:]
    elif name.startswith("set_"):
        parts = name.split("_")
        name = "_".join(parts[1:-1])

    stop = {
        "get",
        "set",
        "on",
        "off",
        "pri",
        "sec",
        "a",
        "b",
        "level",
        "pressure",
        "storage",
        "temperature",
        "state",
    }
    kws = {k for k in name.split("_") if k and k not in stop}
    if "oxy" in kws:
        kws.add("oxygen")
    if "co2" in kws:
        kws.add("carbon")
    return kws


def read_intent_file(path: Path) -> list[str]:
    return [
        ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()
    ]


def dataset_metrics(lines: list[str]) -> dict:
    total = len(lines)
    lowered = [l.lower() for l in lines]
    unique = len(set(lowered))
    dup_rate = 0.0 if total == 0 else (total - unique) / total

    all_tokens = []
    for l in lines:
        all_tokens.extend(tokens(l))
    vocab = len(set(all_tokens))
    ttr = 0.0 if not all_tokens else vocab / len(all_tokens)
    hapax = Counter(all_tokens)
    hapax_ratio = (
        0.0
        if not all_tokens
        else sum(1 for _, c in hapax.items() if c == 1) / len(all_tokens)
    )

    openings = Counter(opening_ngram(l, 3) for l in lines)
    repeated_openings = {k: v for k, v in openings.items() if k and v > 1}
    repeated_opening_rate = (
        0.0 if total == 0 else sum(repeated_openings.values()) / total
    )

    return {
        "lines": total,
        "unique_lines": unique,
        "duplicate_rate": round(dup_rate, 6),
        "token_count": len(all_tokens),
        "vocab_size": vocab,
        "type_token_ratio": round(ttr, 6),
        "hapax_token_ratio": round(hapax_ratio, 6),
        "distinct_opening_3grams": len([k for k in openings if k]),
        "opening_3gram_repeat_rate": round(repeated_opening_rate, 6),
        "top_opening_3grams": openings.most_common(10),
    }


def load_jsonl_texts(path: Path) -> tuple[list[str], list[list[str]]]:
    texts = []
    labels = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            texts.append(obj["text"].strip())
            labels.append(obj["intents"])
    return texts, labels


def run() -> None:
    manifest = json.loads((DATA / "intent_manifest.json").read_text(encoding="utf-8"))
    intents: list[str] = manifest["intents"]

    per_intent = {}
    all_intent_lines = []
    keyword_over = {}

    for intent in intents:
        path = INTENTS_DIR / f"{intent}.txt"
        lines = read_intent_file(path)
        per_intent[intent] = dataset_metrics(lines)
        all_intent_lines.extend(lines)

        kws = extract_keywords(intent)
        if kws:
            hit = 0
            for ln in lines:
                tset = set(tokens(ln))
                if tset.intersection(kws):
                    hit += 1
            keyword_over[intent] = round(hit / len(lines), 6)
        else:
            keyword_over[intent] = 0.0

    all_metrics = dataset_metrics(all_intent_lines)

    multi_texts, multi_labels = load_jsonl_texts(DATA / "multi_intent.jsonl")
    hard_texts, hard_labels = load_jsonl_texts(DATA / "hard_eval.jsonl")

    multi_sizes = [len(x) for x in multi_labels]
    hard_sizes = [len(x) for x in hard_labels]

    intent_counts = [per_intent[i]["lines"] for i in intents]
    output = {
        "intent_file_count": len(intents),
        "intent_counts": {
            "min": min(intent_counts),
            "median": statistics.median(intent_counts),
            "max": max(intent_counts),
        },
        "intent_dataset_metrics": all_metrics,
        "keyword_overreliance": {
            "mean_hit_rate": round(statistics.mean(keyword_over.values()), 6),
            "max_hit_rate": round(max(keyword_over.values()), 6),
            "top_10_intents": sorted(
                keyword_over.items(), key=lambda x: x[1], reverse=True
            )[:10],
        },
        "multi_intent": {
            "rows": len(multi_texts),
            "metrics": dataset_metrics(multi_texts),
            "intent_count_distribution": dict(Counter(multi_sizes)),
        },
        "hard_eval": {
            "rows": len(hard_texts),
            "metrics": dataset_metrics(hard_texts),
            "intent_count_distribution": dict(Counter(hard_sizes)),
        },
    }

    out_path = ROOT / "runs" / "diversity_audit.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    run()
