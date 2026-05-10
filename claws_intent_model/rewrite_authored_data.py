import json
import random
import re
import statistics
from pathlib import Path


ROOT = Path(r"C:/Users/beasl/.stuff/school/claws/newvoicemodel/claws_intent_model")
DATA = ROOT / "data"
INTENTS_DIR = DATA / "intents"

MIN_PER_INTENT = 150
TARGET_PER_INTENT = 160
MULTI_TARGET = 2800
HARD_TARGET = 1400


ROLE_BY_SCOPE = {
    "eva1": ["eva one", "eva 1", "suit one", "the first walker", "crew member one"],
    "eva2": ["eva two", "eva 2", "suit two", "the second walker", "crew member two"],
}

VEHICLE_REFERENCES = [
    "the rover",
    "the pressurized rover",
    "the truck",
    "our vehicle",
    "this rig",
]

COMMS_WRAPPERS = [
    "I need a quick read before I continue",
    "Before I commit to this route",
    "For the timeline notes",
    "I am cross-checking telemetry",
    "I am not asking for anything else",
    "I only need this one value",
    "Help me sanity-check this",
    "I want to confirm what I think I saw",
    "Give me one clean status update",
    "I am trying to catch drift early",
]

TIME_HINTS = [
    "right now",
    "for this minute",
    "on this pass",
    "at the current mark",
    "for the present sample",
    "for this checkpoint",
    "on the latest frame",
    "for the current snapshot",
    "at this exact moment",
    "for this leg",
]

PRECISION_HINTS = [
    "rough is fine",
    "I need the exact figure",
    "to one decimal if possible",
    "full precision please",
    "just the headline number",
    "give me the strict reading",
    "rounding is okay",
    "no rounding if you can avoid it",
    "closest whole number works",
    "show me the precise telemetry",
]

METRIC_ALIASES = {
    "cabin_cooling": [
        "cooling loop state",
        "air conditioning status",
        "cabin chiller",
        "cooling system",
    ],
    "cabin_heating": [
        "heater status",
        "cabin heat loop",
        "warming system",
        "thermal heater",
    ],
    "lights_on": ["interior light state", "cabin lamps", "light circuit", "lights"],
    "brakes": ["brake input", "braking command", "pedal value", "stopping control"],
    "throttle": [
        "drive input",
        "power command",
        "acceleration command",
        "throttle channel",
    ],
    "steering": [
        "wheel angle command",
        "steer input",
        "turn command",
        "steering channel",
    ],
    "rover_pos_x": [
        "x coordinate",
        "east-west position",
        "first position axis",
        "x-axis location",
    ],
    "rover_pos_y": [
        "y coordinate",
        "north-south position",
        "second position axis",
        "y-axis location",
    ],
    "rover_pos_z": [
        "z coordinate",
        "elevation component",
        "vertical position axis",
        "height axis value",
    ],
    "heading": ["bearing", "azimuth", "direction of travel", "vehicle nose direction"],
    "pitch": [
        "fore-aft tilt",
        "pitch angle",
        "nose up-down angle",
        "longitudinal tilt",
    ],
    "roll": ["side tilt", "roll angle", "left-right lean", "lateral tilt"],
    "distance_traveled": [
        "odometer distance",
        "distance covered",
        "how far we have driven",
        "ground covered",
    ],
    "speed": ["current pace", "velocity", "travel speed", "drive speed"],
    "sunlight": [
        "sun exposure",
        "illumination level",
        "solar intensity",
        "light hitting us",
    ],
    "surface_incline": ["grade", "slope under us", "terrain incline", "surface angle"],
    "lidar": ["range scan", "distance scanner result", "lidar return", "obstacle scan"],
    "oxygen_storage": [
        "oxygen reserve",
        "o2 tank reserve",
        "remaining breathable supply",
        "stored oxygen",
    ],
    "oxygen_pressure": [
        "o2 line pressure",
        "oxygen line pressure",
        "supply pressure",
        "oxygen system pressure",
    ],
    "cabin_pressure": [
        "internal pressure",
        "cabin atmosphere pressure",
        "hab pressure",
        "inside pressure",
    ],
    "cabin_temperature": [
        "inside temperature",
        "cabin thermal reading",
        "hab temperature",
        "interior temp",
    ],
    "external_temp": [
        "outside temperature",
        "ambient external temp",
        "surface air temp",
        "exterior thermal",
    ],
    "coolant_pressure": [
        "coolant loop pressure",
        "thermal loop pressure",
        "coolant line pressure",
        "cooling circuit pressure",
    ],
    "coolant_storage": [
        "coolant reserve",
        "coolant tank level",
        "thermal fluid inventory",
        "remaining coolant",
    ],
    "primary_battery_level": [
        "primary pack charge",
        "main battery reserve",
        "battery one state of charge",
        "primary power reserve",
    ],
    "secondary_battery_level": [
        "secondary pack charge",
        "backup battery reserve",
        "battery two state of charge",
        "secondary power reserve",
    ],
    "rover_elapsed_time": [
        "mission elapsed time",
        "clock since start",
        "runtime",
        "elapsed rover time",
    ],
    "sim_running": [
        "simulation state",
        "whether sim is live",
        "sim active flag",
        "sim run status",
    ],
    "dust_connected": [
        "dust system link",
        "dust sensor connection",
        "dust module online state",
        "dust feed connected",
    ],
    "distance_from_base": [
        "range to base",
        "how far from base camp",
        "base distance",
        "distance back home",
    ],
    "oxygen_tank": [
        "oxygen tank fill",
        "o2 cylinder level",
        "tank reserve",
        "breathing tank level",
    ],
    "battery_level": [
        "overall charge",
        "power reserve",
        "remaining battery",
        "state of charge",
    ],
    "fan_pri_rpm": [
        "primary fan speed",
        "fan one rpm",
        "main circulation fan",
        "first fan rotation",
    ],
    "fan_sec_rpm": [
        "secondary fan speed",
        "fan two rpm",
        "backup circulation fan",
        "second fan rotation",
    ],
    "scrubber_a_co2_storage": [
        "scrubber a loading",
        "co2 load in canister a",
        "a-side scrubber fill",
        "carbon dioxide held by scrubber a",
    ],
    "scrubber_b_co2_storage": [
        "scrubber b loading",
        "co2 load in canister b",
        "b-side scrubber fill",
        "carbon dioxide held by scrubber b",
    ],
    "cabin_temperature_target": [
        "temperature setpoint",
        "target cabin temp",
        "desired interior temperature",
        "thermal target",
    ],
    "oxy_pri_storage": [
        "primary oxygen reserve",
        "main o2 tank content",
        "primary breathable reserve",
        "oxygen storage on the main tank",
    ],
    "oxy_sec_storage": [
        "secondary oxygen reserve",
        "backup o2 tank content",
        "secondary breathable reserve",
        "oxygen storage on the backup tank",
    ],
    "oxy_pri_pressure": [
        "primary oxygen pressure",
        "main o2 feed pressure",
        "pressure on the primary oxygen line",
        "main breathable line pressure",
    ],
    "oxy_sec_pressure": [
        "secondary oxygen pressure",
        "backup o2 feed pressure",
        "pressure on the backup oxygen line",
        "secondary breathable line pressure",
    ],
    "suit_pressure_oxy": [
        "oxygen partial pressure in the suit",
        "suit o2 partial",
        "oxygen component of suit pressure",
        "o2 pressure inside the suit",
    ],
    "suit_pressure_co2": [
        "co2 partial pressure in the suit",
        "suit carbon dioxide partial",
        "co2 component of suit pressure",
        "carbon dioxide pressure inside the suit",
    ],
    "suit_pressure_other": [
        "other-gas suit pressure",
        "non-o2 non-co2 pressure",
        "remaining gas contribution",
        "other components in suit pressure",
    ],
    "suit_pressure_total": [
        "total suit pressure",
        "overall suit pressure",
        "full suit pressure",
        "combined suit pressure",
    ],
    "helmet_pressure_co2": [
        "helmet co2 pressure",
        "carbon dioxide pressure in the helmet",
        "co2 inside helmet volume",
        "helmet carbon dioxide partial",
    ],
    "temperature": [
        "suit temperature",
        "thermal state in the suit",
        "wearable temperature",
        "suit thermal reading",
    ],
    "coolant_gas_pressure": [
        "gas-side coolant pressure",
        "coolant gas loop pressure",
        "pressure on gaseous coolant",
        "gas coolant line pressure",
    ],
    "coolant_liquid_pressure": [
        "liquid-side coolant pressure",
        "coolant liquid loop pressure",
        "pressure on liquid coolant",
        "liquid coolant line pressure",
    ],
    "heart_rate": ["pulse", "heart rate", "biometric rate", "cardiac pace"],
    "oxy_consumption": [
        "oxygen burn rate",
        "o2 usage rate",
        "breathable consumption rate",
        "oxygen draw",
    ],
    "co2_production": [
        "co2 generation rate",
        "carbon dioxide output",
        "co2 output rate",
        "carbon dioxide production",
    ],
    "eva_elapsed_time": [
        "eva elapsed time",
        "time spent outside",
        "clock on the walk",
        "eva runtime",
    ],
}


def split_intent(intent: str) -> tuple[str, str, str, str | None]:
    scope = "pr"
    root = intent
    if intent.endswith("_eva1"):
        scope = "eva1"
        root = intent[: -len("_eva1")]
    elif intent.endswith("_eva2"):
        scope = "eva2"
        root = intent[: -len("_eva2")]

    if root.startswith("set_"):
        parts = root.split("_")
        return "set", "_".join(parts[1:-1]), scope, parts[-1]
    return "get", root[4:], scope, None


def maybe(rng: random.Random, threshold: float) -> bool:
    return rng.random() < threshold


def build_get_text(
    metric: str, scope: str, rng: random.Random, explicit_pr: bool
) -> str:
    alias = rng.choice(METRIC_ALIASES.get(metric, [metric.replace("_", " ")]))
    time_hint = rng.choice(TIME_HINTS)
    precision = rng.choice(PRECISION_HINTS)
    wrapper = rng.choice(COMMS_WRAPPERS)
    signal = rng.choice(
        [
            "short answer",
            "single number",
            "plain readout",
            "straight telemetry",
            "clean callout",
            "fast status",
            "direct read",
            "quick value",
        ]
    )
    prelude = rng.choice(
        [
            "",
            "I am balancing risk here, ",
            "I am trying to avoid a bad guess, ",
            "I do not need commentary, ",
            "No extra detail needed, ",
            "If you can answer in one line, ",
            "I am making a go-no-go call, ",
            "This is just a quick instrument check, ",
            "Before I call this stable, ",
            "I am verifying one channel, ",
        ]
    )

    ask_variants = [
        f"{prelude}what does {alias} look like {time_hint}?",
        f"{prelude}can you pull {alias} {time_hint}; {precision}.",
        f"{prelude}I need {alias} {time_hint}.",
        f"{prelude}read out {alias} {time_hint}.",
        f"{prelude}how is {alias} tracking {time_hint}?",
        f"{prelude}give me the latest on {alias} {time_hint}.",
        f"{prelude}check {alias} {time_hint} and call it out.",
        f"{prelude}I want the current {alias}; {precision}.",
        f"{prelude}please report {alias} {time_hint}.",
        f"{prelude}what value are we carrying for {alias} {time_hint}?",
        f"{prelude}{wrapper.lower()}, I need {alias} {time_hint}.",
        f"{prelude}for this decision, send {signal} for {alias} {time_hint}.",
        f"{prelude}log {alias} {time_hint} for me; {precision}.",
        f"{prelude}I am checking drift, so call {alias} {time_hint}.",
        f"{prelude}where is {alias} sitting {time_hint}?",
        f"{prelude}pin down {alias} {time_hint}; {signal} only.",
        f"{prelude}send a quick number for {alias} {time_hint}.",
        f"{prelude}I am validating the panel, read {alias} {time_hint}.",
        f"{prelude}just tell me {alias} {time_hint} and move on.",
        f"{prelude}give {alias} {time_hint}; {precision}.",
    ]

    base = rng.choice(ask_variants)
    if maybe(rng, 0.45):
        base = f"{wrapper}, {base[0].lower() + base[1:]}"

    if scope == "pr":
        if explicit_pr:
            vehicle = rng.choice(VEHICLE_REFERENCES)
            pr_forms = [
                f"For {vehicle}, {base[0].lower() + base[1:]}",
                f"On {vehicle}, {base[0].lower() + base[1:]}",
                f"Give me {vehicle} telemetry: {alias} {time_hint}.",
                f"Report {alias} on {vehicle} {time_hint}.",
                f"I am focused on {vehicle}; call out {alias} {time_hint}.",
            ]
            return rng.choice(pr_forms)
        return base

    actor = rng.choice(ROLE_BY_SCOPE[scope])
    eva_forms = [
        f"For {actor}, {base[0].lower() + base[1:]}",
        f"I only need {actor}: {alias} {time_hint}.",
        f"Call out {alias} for {actor} {time_hint}.",
        f"What is {actor} carrying for {alias} {time_hint}?",
        f"Read {actor} {alias} {time_hint}.",
        f"Give me {actor} {alias} {time_hint}, {precision}.",
        f"I am focused on {actor}; report {alias} {time_hint}.",
        f"From {actor}, I need {signal}: {alias} {time_hint}.",
        f"For {actor}, no chatter, just {alias} {time_hint}.",
        f"I need to verify {actor}; where is {alias} {time_hint}?",
        f"Keep this to {actor}: {alias} {time_hint}, {precision}.",
        f"Read the {actor} channel for {alias} {time_hint}.",
    ]
    return rng.choice(eva_forms)


def build_set_text(metric: str, state: str, rng: random.Random) -> str:
    action = "on" if state == "on" else "off"
    targets = {
        "lights": ["cabin lights", "interior lamps", "the light circuit", "lighting"],
        "cabin_cooling": [
            "cabin cooling",
            "air conditioning",
            "cooling loop",
            "the chiller",
        ],
        "cabin_heating": ["cabin heating", "heater", "warming loop", "thermal heat"],
    }
    alias = rng.choice(targets.get(metric, [metric.replace("_", " ")]))
    prefaces = [
        "",
        "Before we proceed, ",
        "For cabin comfort, ",
        "For visibility, ",
        "As a quick config change, ",
        "One command only: ",
        "I am adjusting settings now, ",
        "During this segment, ",
        "On this leg, ",
        "For the next checkpoint, ",
    ]
    vehicles = [
        "",
        " on the rover",
        " on our vehicle",
        " in this cabin",
        " for the crew",
    ]
    urgency = ["", " now", " as soon as possible", " when ready", " immediately"]
    closers = [
        "",
        " and confirm",
        " then leave it",
        " and keep that state",
        " for this phase",
    ]
    imperative = [
        f"turn {alias} {action}",
        f"set {alias} {action}",
        f"switch {alias} {action}",
        f"move {alias} to {action}",
        f"place {alias} in the {action} state",
        f"make {alias} {action}",
        f"flip {alias} {action}",
        f"keep {alias} {action}",
    ]
    stems = [
        f"{rng.choice(prefaces)}{rng.choice(imperative)}{rng.choice(vehicles)}{rng.choice(urgency)}{rng.choice(closers)}.",
        f"{rng.choice(prefaces)}I need {alias} {action}{rng.choice(vehicles)}{rng.choice(urgency)}{rng.choice(closers)}.",
        f"{rng.choice(prefaces)}Can you put {alias} {action}{rng.choice(vehicles)}{rng.choice(urgency)}{rng.choice(closers)}?",
        f"{rng.choice(prefaces)}Please leave {alias} {action}{rng.choice(vehicles)}{rng.choice(closers)}.",
        f"{rng.choice(prefaces)}Setpoint change: {alias} should be {action}{rng.choice(vehicles)}{rng.choice(closers)}.",
        f"{rng.choice(prefaces)}I want {alias} shifted {action}{rng.choice(vehicles)}{rng.choice(urgency)}{rng.choice(closers)}.",
        f"{rng.choice(prefaces)}Apply {action} to {alias}{rng.choice(vehicles)}{rng.choice(urgency)}{rng.choice(closers)}.",
        f"{rng.choice(prefaces)}Mark {alias} as {action}{rng.choice(vehicles)}{rng.choice(urgency)}{rng.choice(closers)}.",
    ]
    return (
        re.sub(r"\s+", " ", rng.choice(stems))
        .replace(" .", ".")
        .replace(" ?", "?")
        .strip()
    )


def unique_opening_guard(
    lines: list[str], candidate: str, max_opening_count: int = 6
) -> bool:
    tokens = re.findall(r"[a-z0-9']+", candidate.lower())
    if not tokens:
        return False
    opening = " ".join(tokens[:3])
    opens = {}
    for ln in lines:
        t = re.findall(r"[a-z0-9']+", ln.lower())
        k = " ".join(t[:3]) if t else ""
        opens[k] = opens.get(k, 0) + 1
    return opens.get(opening, 0) < max_opening_count


def generate_intent_lines(intent: str, count: int) -> list[str]:
    mode, metric, scope, state = split_intent(intent)
    rng = random.Random(f"intent::{intent}::freeform")
    lines: list[str] = []
    seen = set()
    tries = 0

    while len(lines) < count and tries < count * 300:
        tries += 1
        if mode == "set":
            candidate = build_set_text(metric, state or "on", rng)
        else:
            explicit_pr = scope == "pr" and maybe(rng, 0.35)
            candidate = build_get_text(metric, scope, rng, explicit_pr)

        c = re.sub(r"\s+", " ", candidate.strip())
        if c.lower() in seen:
            continue
        if not unique_opening_guard(lines, c):
            continue
        seen.add(c.lower())
        lines.append(c)

    if len(lines) < count:
        raise RuntimeError(
            f"Could not generate enough lines for {intent}: {len(lines)}"
        )
    return lines


def sample_segment(intent: str, rng: random.Random) -> str:
    mode, metric, scope, state = split_intent(intent)
    if mode == "set":
        return build_set_text(metric, state or "on", rng).rstrip(".")
    explicit_pr = scope == "pr" and maybe(rng, 0.35)
    return build_get_text(metric, scope, rng, explicit_pr).rstrip(".")


def make_multi_row(labels: list[str], rng: random.Random) -> dict:
    segments = [sample_segment(label, rng) for label in labels]
    joiners = [" while also ", "; then ", ", and also ", " plus ", " followed by "]
    text = segments[0]
    for seg in segments[1:]:
        text += rng.choice(joiners) + seg[0].lower() + seg[1:]
    if not text.endswith((".", "?")):
        text += "."
    return {"text": text, "intents": labels}


def validate_jsonl(path: Path, valid_intents: set[str], min_rows: int) -> int:
    rows = 0
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            rows += 1
            obj = json.loads(line)
            if "text" not in obj or "intents" not in obj:
                raise RuntimeError(f"Invalid row shape in {path}")
            if not obj["text"].strip():
                raise RuntimeError(f"Blank text in {path}")
            for label in obj["intents"]:
                if label not in valid_intents:
                    raise RuntimeError(f"Unknown intent {label} in {path}")
    if rows < min_rows:
        raise RuntimeError(f"{path} only has {rows} rows, need {min_rows}")
    return rows


def run() -> None:
    manifest = json.loads((DATA / "intent_manifest.json").read_text(encoding="utf-8"))
    intents: list[str] = manifest["intents"]
    valid_intents = set(intents)

    counts = []
    for intent in intents:
        lines = generate_intent_lines(intent, TARGET_PER_INTENT)
        out_file = INTENTS_DIR / f"{intent}.txt"
        out_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
        counts.append(len(lines))

    rng = random.Random("multi-and-hard-freeform")
    overlap_core = [
        "get_primary_battery_level",
        "get_secondary_battery_level",
        "get_battery_level",
        "get_fan_pri_rpm",
        "get_fan_sec_rpm",
        "get_scrubber_a_co2_storage",
        "get_scrubber_b_co2_storage",
        "get_cabin_temperature",
        "get_cabin_temperature_target",
        "get_oxygen_storage",
        "get_oxygen_tank",
        "get_oxygen_pressure",
        "get_temperature_eva1",
        "get_temperature_eva2",
        "get_heart_rate_eva1",
        "get_heart_rate_eva2",
    ]

    multi_rows = []
    while len(multi_rows) < MULTI_TARGET:
        k = rng.choices([2, 3, 4], weights=[0.15, 0.45, 0.40], k=1)[0]
        if maybe(rng, 0.65):
            picks = set(rng.sample(overlap_core, min(k, len(overlap_core))))
            while len(picks) < k:
                picks.add(rng.choice(intents))
            labels = list(picks)
            rng.shuffle(labels)
        else:
            labels = rng.sample(intents, k)
        multi_rows.append(make_multi_row(labels, rng))

    hard_rows = []
    while len(hard_rows) < HARD_TARGET:
        k = rng.choices([3, 4], weights=[0.4, 0.6], k=1)[0]
        picks = set()
        picks.add(
            rng.choice(
                [
                    "get_battery_level",
                    "get_primary_battery_level",
                    "get_secondary_battery_level",
                    "get_battery_level_eva2",
                    "get_primary_battery_level_eva1",
                    "get_secondary_battery_level_eva1",
                ]
            )
        )
        picks.add(
            rng.choice(
                [
                    "get_temperature_eva1",
                    "get_temperature_eva2",
                    "get_cabin_temperature",
                    "get_external_temp",
                    "get_cabin_temperature_target",
                ]
            )
        )
        picks.add(
            rng.choice(
                [
                    "get_oxygen_storage",
                    "get_oxygen_tank",
                    "get_oxy_pri_storage_eva1",
                    "get_oxy_sec_storage_eva2",
                    "get_oxygen_pressure",
                    "get_oxy_pri_pressure_eva2",
                ]
            )
        )
        while len(picks) < k:
            picks.add(rng.choice(overlap_core))
        labels = list(picks)
        rng.shuffle(labels)
        hard_rows.append(make_multi_row(labels, rng))

    multi_path = DATA / "multi_intent.jsonl"
    hard_path = DATA / "hard_eval.jsonl"
    with multi_path.open("w", encoding="utf-8") as f:
        for row in multi_rows:
            f.write(json.dumps(row) + "\n")
    with hard_path.open("w", encoding="utf-8") as f:
        for row in hard_rows:
            f.write(json.dumps(row) + "\n")

    multi_count = validate_jsonl(multi_path, valid_intents, 2600)
    hard_count = validate_jsonl(hard_path, valid_intents, 1300)

    if min(counts) < MIN_PER_INTENT:
        raise RuntimeError("Some intent files are below 150 lines")

    print(
        json.dumps(
            {
                "intent_files": len(intents),
                "intent_min": min(counts),
                "intent_median": statistics.median(counts),
                "intent_max": max(counts),
                "multi_rows": multi_count,
                "hard_rows": hard_count,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    run()
