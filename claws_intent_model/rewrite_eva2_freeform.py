from __future__ import annotations

import random
from pathlib import Path


ROOT = Path(__file__).resolve().parent / "data" / "intents"
TARGET_LINES = 160


METRIC_MAP = {
    "get_battery_level": [
        "battery level",
        "remaining battery",
        "state of charge",
        "charge level",
        "power reserve",
    ],
    "get_eva_elapsed_time": [
        "eva elapsed time",
        "time outside",
        "mission elapsed for this eva",
        "suit two mission clock",
        "elapsed clock",
    ],
    "get_co2_production": [
        "co2 production",
        "carbon dioxide production",
        "co2 generation rate",
        "co2 output",
        "carbon dioxide output",
    ],
    "get_oxy_consumption": [
        "oxygen consumption",
        "o2 consumption",
        "oxygen use rate",
        "oxygen draw",
        "o2 burn rate",
    ],
    "get_heart_rate": [
        "heart rate",
        "pulse",
        "cardiac rate",
        "bpm",
        "biometric rate",
    ],
    "get_coolant_liquid_pressure": [
        "coolant liquid pressure",
        "liquid loop pressure",
        "coolant loop liquid pressure",
        "liquid coolant pressure",
        "pressure in the liquid coolant loop",
    ],
    "get_coolant_gas_pressure": [
        "coolant gas pressure",
        "gas loop coolant pressure",
        "coolant loop gas pressure",
        "gaseous coolant pressure",
        "pressure in the gas coolant loop",
    ],
    "get_coolant_storage": [
        "coolant storage",
        "coolant reserve",
        "remaining coolant",
        "coolant tank level",
        "coolant volume left",
    ],
    "get_temperature": [
        "suit temperature",
        "internal temperature",
        "cabin-side suit temp",
        "thermal reading",
        "temp inside the suit",
    ],
    "get_scrubber_b_co2_storage": [
        "scrubber b co2 storage",
        "scrubber b carbon dioxide storage",
        "co2 load in scrubber b",
        "scrubber b co2 level",
        "scrubber b stored co2",
    ],
    "get_scrubber_a_co2_storage": [
        "scrubber a co2 storage",
        "scrubber a carbon dioxide storage",
        "co2 load in scrubber a",
        "scrubber a co2 level",
        "scrubber a stored co2",
    ],
    "get_fan_sec_rpm": [
        "secondary fan rpm",
        "backup fan speed",
        "secondary circulation fan rpm",
        "fan two rpm",
        "secondary fan rotational speed",
    ],
    "get_fan_pri_rpm": [
        "primary fan rpm",
        "main fan speed",
        "primary circulation fan rpm",
        "fan one rpm",
        "primary fan rotational speed",
    ],
    "get_helmet_pressure_co2": [
        "helmet co2 pressure",
        "co2 partial pressure in the helmet",
        "helmet carbon dioxide pressure",
        "helmet-side co2 pressure",
        "co2 pressure at the helmet",
    ],
    "get_suit_pressure_total": [
        "total suit pressure",
        "overall suit pressure",
        "combined suit pressure",
        "full pressure in the suit",
        "suit total pressure",
    ],
    "get_suit_pressure_other": [
        "other-gas suit pressure",
        "suit pressure for other gases",
        "non-oxygen non-co2 suit pressure",
        "other constituent pressure in the suit",
        "other gas pressure inside suit two",
    ],
    "get_suit_pressure_co2": [
        "suit co2 pressure",
        "co2 pressure in the suit",
        "carbon dioxide suit pressure",
        "co2 partial pressure in suit two",
        "suit-side co2 pressure",
    ],
    "get_suit_pressure_oxy": [
        "suit oxygen pressure",
        "o2 pressure in the suit",
        "oxygen partial pressure",
        "suit-side oxygen pressure",
        "oxygen pressure inside suit two",
    ],
    "get_oxy_sec_pressure": [
        "secondary oxygen pressure",
        "o2 secondary line pressure",
        "backup oxygen pressure",
        "secondary o2 pressure",
        "pressure on the secondary oxygen side",
    ],
    "get_oxy_pri_pressure": [
        "primary oxygen pressure",
        "o2 primary line pressure",
        "main oxygen pressure",
        "primary o2 pressure",
        "pressure on the primary oxygen side",
    ],
    "get_oxy_sec_storage": [
        "secondary oxygen storage",
        "backup o2 tank level",
        "secondary oxygen reserve",
        "o2 in the secondary tank",
        "remaining oxygen in tank two",
    ],
    "get_oxy_pri_storage": [
        "primary oxygen storage",
        "main o2 tank level",
        "primary oxygen reserve",
        "o2 in the primary tank",
        "remaining oxygen in tank one",
    ],
}


CONTEXTS = [
    "eva2",
    "eva 2",
    "eva two",
    "suit two",
    "suit 2",
    "second walker",
    "the second walker",
    "crew two",
    "crew 2",
    "crew member two",
    "walker two",
    "astronaut two",
    "our second eva",
    "the suit two channel",
    "the eva two feed",
    "the crew two loop",
    "number two suit",
]

TIME_REFS = [
    "right now",
    "at this moment",
    "this minute",
    "on the latest sample",
    "for the current frame",
    "at this checkpoint",
    "for this leg",
    "as of now",
    "on this pass",
    "for the live read",
]

POLISH = [
    "numbers only",
    "keep it brief",
    "no extra chatter",
    "plain readout",
    "exact value if available",
    "quick callout is fine",
    "just the telemetry",
    "one-line answer",
    "raw value works",
    "short response please",
]

LEADS = [
    "quick status",
    "radio check",
    "for planning",
    "before we continue",
    "while i log this",
    "sanity check",
    "small cross-check",
    "flight note",
    "heads up",
    "one fast check",
    "tiny confirm",
    "for my worksheet",
    "for timeline tracking",
    "i am comparing channels",
    "let me verify this",
]

FILLERS = ["uh", "um", "okay", "copy", "stand by", "right", "yep"]


def squash_spaces(text: str) -> str:
    return " ".join(text.split())


def generate_line(metric: str) -> str:
    context = random.choice(CONTEXTS)
    metric_phrase = random.choice(METRIC_MAP[metric])
    time_ref = random.choice(TIME_REFS)
    polish = random.choice(POLISH)
    lead = random.choice(LEADS)
    filler = random.choice(FILLERS)

    builders = [
        f"{lead}, what is {metric_phrase} for {context} {time_ref}?",
        f"read {metric_phrase} on {context} {time_ref}, {polish}.",
        f"i need {context} {metric_phrase} {time_ref}, {polish}.",
        f"can you pull {metric_phrase} for {context} {time_ref}?",
        f"{context} check: report {metric_phrase} {time_ref}.",
        f"for {context}, give me {metric_phrase} {time_ref}; {polish}.",
        f"{filler}, i only care about {context} {metric_phrase} {time_ref}.",
        f"what are we showing on {context} for {metric_phrase} {time_ref}?",
        f"log request: {metric_phrase} from {context} {time_ref}.",
        f"say the {metric_phrase} on {context} {time_ref}, {polish}.",
        f"from {context}, call out {metric_phrase} {time_ref}.",
        f"check {context} and tell me the {metric_phrase} {time_ref}.",
        f"i am watching {context}; where is {metric_phrase} {time_ref}?",
        f"for the {context} stream, i need {metric_phrase} {time_ref}.",
        f"give {metric_phrase} for {context}, {time_ref}, {polish}.",
        f"confirm {metric_phrase} on {context} {time_ref} for me.",
        f"read back {context} {metric_phrase} {time_ref}, please.",
        f"just to verify, {metric_phrase} for {context} {time_ref}?",
        f"on {context}, i want the {metric_phrase} {time_ref}.",
        f"{lead}: {context} {metric_phrase} {time_ref}, {polish}.",
        f"what does {context} have for {metric_phrase} {time_ref}?",
        f"{context} only, report {metric_phrase} {time_ref}.",
        f"for {context} right now, read the {metric_phrase}; {polish}.",
        f"i am auditing {context}, send {metric_phrase} {time_ref}.",
        f"{filler}, check {context} and give me {metric_phrase} {time_ref}.",
    ]
    line = random.choice(builders)
    return squash_spaces(line)


def rewrite_file(path: Path) -> tuple[int, int]:
    metric_key = path.stem[: -len("_eva2")]
    if metric_key not in METRIC_MAP:
        raise ValueError(f"No metric map for {metric_key}")

    lines: list[str] = []
    seen: set[str] = set()
    attempts = 0

    while len(lines) < TARGET_LINES:
        attempts += 1
        if attempts > 20000:
            raise RuntimeError(f"Could not build enough unique lines for {path.name}")
        candidate = generate_line(metric_key)
        if candidate in seen:
            continue
        lines.append(candidate)
        seen.add(candidate)

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(lines), len(lines) - len(seen)


def main() -> None:
    files = sorted(ROOT.glob("*_eva2.txt"))
    if not files:
        raise RuntimeError("No EVA2 files found")

    processed = 0
    for file_path in files:
        count, dupes = rewrite_file(file_path)
        if count < 140:
            raise RuntimeError(f"{file_path.name} has too few lines: {count}")
        if dupes != 0:
            raise RuntimeError(f"{file_path.name} has duplicate lines")
        processed += 1

    print(f"processed={processed}")


if __name__ == "__main__":
    main()
