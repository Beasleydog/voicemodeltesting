import json
import random
import re
from pathlib import Path


ROOT = Path(r"C:/Users/beasl/.stuff/school/claws/newvoicemodel/claws_intent_model")
DATA_DIR = ROOT / "data"
INTENTS_DIR = DATA_DIR / "intents"
MANIFEST = DATA_DIR / "intent_manifest.json"
MIN_LINES = 140
TARGET_LINES = 160


GET_TOPICS = {
    "cabin_cooling": {
        "direct": ["cabin cooling", "cooling loop", "AC status", "chiller state"],
        "indirect": [
            "how warm the cabin control side is running",
            "whether climate control is keeping up",
        ],
    },
    "cabin_heating": {
        "direct": ["cabin heating", "heater loop", "heat system", "warming circuit"],
        "indirect": [
            "how much heat support we have",
            "whether the cabin is being warmed",
        ],
    },
    "lights_on": {
        "direct": ["lights", "cabin lights", "lamp state", "light circuit"],
        "indirect": [
            "if we are lit up inside",
            "whether the cabin is bright right now",
        ],
    },
    "brakes": {
        "direct": ["brake input", "brake command", "braking channel", "pedal value"],
        "indirect": [
            "how hard we are holding back",
            "whether we are currently on the brakes",
        ],
    },
    "throttle": {
        "direct": ["throttle", "drive input", "accel command", "power request"],
        "indirect": [
            "how much push we are giving it",
            "whether we are asking for more drive",
        ],
    },
    "steering": {
        "direct": ["steering", "steer command", "wheel angle", "turn input"],
        "indirect": [
            "how much turn is dialed in",
            "whether we are cranked left or right",
        ],
    },
    "rover_pos_x": {
        "direct": [
            "x position",
            "x coordinate",
            "east-west coordinate",
            "first position axis",
        ],
        "indirect": [
            "where we sit on the east-west line",
            "our horizontal map offset on x",
        ],
    },
    "rover_pos_y": {
        "direct": [
            "y position",
            "y coordinate",
            "north-south coordinate",
            "second position axis",
        ],
        "indirect": ["where we sit on the north-south line", "our map offset on y"],
    },
    "rover_pos_z": {
        "direct": ["z position", "z coordinate", "elevation", "vertical coordinate"],
        "indirect": ["how high up we are", "our current vertical offset"],
    },
    "heading": {
        "direct": ["heading", "bearing", "azimuth", "nose direction"],
        "indirect": ["which way we are pointed", "our travel direction"],
    },
    "pitch": {
        "direct": ["pitch", "pitch angle", "fore-aft tilt", "nose up-down angle"],
        "indirect": ["how far nose up we are", "our front-back tilt"],
    },
    "roll": {
        "direct": ["roll", "roll angle", "side lean", "left-right tilt"],
        "indirect": ["how much we are leaning sideways", "our lateral tilt"],
    },
    "distance_traveled": {
        "direct": [
            "distance traveled",
            "odometer",
            "distance covered",
            "ground covered",
        ],
        "indirect": ["how far we have gone", "our driven distance so far"],
    },
    "speed": {
        "direct": ["speed", "velocity", "current pace", "drive speed"],
        "indirect": ["how fast we are moving", "our current movement rate"],
    },
    "sunlight": {
        "direct": ["sunlight", "solar intensity", "illumination", "sun exposure"],
        "indirect": ["how much sun we are getting", "how bright it is on the hull"],
    },
    "surface_incline": {
        "direct": ["surface incline", "grade", "slope", "terrain angle"],
        "indirect": ["how steep it is under us", "how tilted the ground is"],
    },
    "lidar": {
        "direct": ["lidar", "range scan", "obstacle scan", "distance scanner"],
        "indirect": ["what the scanner sees ahead", "our proximity scan result"],
    },
    "oxygen_storage": {
        "direct": ["oxygen storage", "oxygen reserve", "O2 reserve", "stored oxygen"],
        "indirect": [
            "how much breathable supply we still have",
            "remaining air reserve",
        ],
    },
    "oxygen_pressure": {
        "direct": [
            "oxygen pressure",
            "O2 line pressure",
            "oxygen line",
            "supply pressure",
        ],
        "indirect": [
            "how hard the oxygen line is running",
            "our O2 feed pressure state",
        ],
    },
    "cabin_pressure": {
        "direct": [
            "cabin pressure",
            "internal pressure",
            "inside pressure",
            "hab pressure",
        ],
        "indirect": ["how pressurized the cabin is", "inside atmosphere pressure"],
    },
    "cabin_temperature": {
        "direct": [
            "cabin temperature",
            "inside temp",
            "interior temperature",
            "hab temperature",
        ],
        "indirect": ["how warm it feels inside", "interior thermal state"],
    },
    "external_temp": {
        "direct": [
            "external temperature",
            "outside temp",
            "ambient temp",
            "exterior thermal",
        ],
        "indirect": ["how cold it is outside", "surface-side thermal reading"],
    },
    "coolant_pressure": {
        "direct": [
            "coolant pressure",
            "coolant loop pressure",
            "thermal loop pressure",
            "cooling circuit pressure",
        ],
        "indirect": [
            "how hard the coolant loop is pushing",
            "cooling line pressure state",
        ],
    },
    "coolant_storage": {
        "direct": [
            "coolant storage",
            "coolant reserve",
            "coolant tank level",
            "remaining coolant",
        ],
        "indirect": ["how much coolant we have left", "thermal fluid remaining"],
    },
    "primary_battery_level": {
        "direct": [
            "primary battery",
            "main battery level",
            "primary charge",
            "battery one charge",
        ],
        "indirect": ["how full the main pack is", "remaining charge on pack one"],
    },
    "secondary_battery_level": {
        "direct": [
            "secondary battery",
            "backup battery level",
            "secondary charge",
            "battery two charge",
        ],
        "indirect": ["how full the backup pack is", "remaining charge on pack two"],
    },
    "rover_elapsed_time": {
        "direct": ["elapsed time", "mission time", "runtime", "clock since start"],
        "indirect": [
            "how long this rover session has been going",
            "time on task so far",
        ],
    },
    "sim_running": {
        "direct": [
            "sim running flag",
            "simulation state",
            "sim status",
            "sim active state",
        ],
        "indirect": ["if the sim is live", "whether the simulation is still running"],
    },
    "dust_connected": {
        "direct": [
            "dust connection",
            "dust feed link",
            "dust module state",
            "dust sensor connection",
        ],
        "indirect": [
            "if the dust feed is online",
            "whether the dust module is connected",
        ],
    },
    "distance_from_base": {
        "direct": [
            "distance from base",
            "range to base",
            "base distance",
            "distance back home",
        ],
        "indirect": ["how far we are from base", "return distance to base camp"],
    },
    "oxygen_tank": {
        "direct": [
            "oxygen tank",
            "O2 tank level",
            "tank fill",
            "oxygen cylinder level",
        ],
        "indirect": ["how full the oxygen tank is", "remaining tanked oxygen"],
    },
    "battery_level": {
        "direct": [
            "battery level",
            "overall charge",
            "state of charge",
            "power reserve",
        ],
        "indirect": ["how much power we have left", "remaining battery on board"],
    },
    "fan_pri_rpm": {
        "direct": [
            "primary fan rpm",
            "fan one rpm",
            "main fan speed",
            "primary circulation fan",
        ],
        "indirect": ["how fast fan one is spinning", "main circulation spin rate"],
    },
    "fan_sec_rpm": {
        "direct": [
            "secondary fan rpm",
            "fan two rpm",
            "backup fan speed",
            "secondary circulation fan",
        ],
        "indirect": ["how fast fan two is spinning", "backup circulation spin rate"],
    },
    "scrubber_a_co2_storage": {
        "direct": [
            "scrubber A CO2",
            "A-side scrubber load",
            "canister A CO2",
            "scrubber A storage",
        ],
        "indirect": ["how loaded scrubber A is", "CO2 held in the A canister"],
    },
    "scrubber_b_co2_storage": {
        "direct": [
            "scrubber B CO2",
            "B-side scrubber load",
            "canister B CO2",
            "scrubber B storage",
        ],
        "indirect": ["how loaded scrubber B is", "CO2 held in the B canister"],
    },
    "cabin_temperature_target": {
        "direct": [
            "temperature target",
            "cabin temp setpoint",
            "thermal setpoint",
            "desired cabin temp",
        ],
        "indirect": ["what temp we are aiming for inside", "the cabin comfort target"],
    },
}


SET_TARGETS = {
    "lights": ["lights", "cabin lights", "interior lamps", "light circuit"],
    "cabin_cooling": ["cabin cooling", "AC", "cooling loop", "chiller"],
    "cabin_heating": ["cabin heating", "heater", "heating loop", "cabin heat"],
}


ROVER_REFERENCES = [
    "the rover",
    "our rover",
    "the PR",
    "the pressurized rover",
    "this vehicle",
]

TIME_BITS = [
    "right now",
    "real quick",
    "on this pass",
    "at this checkpoint",
    "for this leg",
    "before we move",
    "for the current frame",
]

CONTEXT_BITS = [
    "quick check",
    "before I continue",
    "need one callout",
    "sanity check",
    "for my log",
    "for go/no-go",
    "panel cross-check",
    "short answer only",
]


def split_intent(intent: str) -> tuple[str, str, str | None]:
    if intent.startswith("get_"):
        return "get", intent[4:], None
    parts = intent.split("_")
    return "set", "_".join(parts[1:-1]), parts[-1]


def clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace(" ?", "?").replace(" ,", ",").replace(" .", ".")
    return s


def maybe_fragment(text: str, rng: random.Random) -> str:
    if rng.random() < 0.17:
        text = text.rstrip(".?")
    if rng.random() < 0.12:
        text = text.lower()
    return text


def opening_key(line: str) -> str:
    tokens = re.findall(r"[a-z0-9']+", line.lower())
    return " ".join(tokens[:4])


def build_get_line(metric: str, rng: random.Random, explicit_pr: bool) -> str:
    topic = GET_TOPICS[metric]
    direct = rng.choice(topic["direct"])
    indirect = rng.choice(topic["indirect"])
    t = rng.choice(TIME_BITS)
    c = rng.choice(CONTEXT_BITS)
    rover = rng.choice(ROVER_REFERENCES)

    styles = [
        f"{direct} {t}",
        f"what's {direct} {t}?",
        f"can I get {direct} {t}",
        f"{c}: {direct}",
        f"give me {direct}, {t}",
        f"where is {direct} sitting",
        f"read {direct} back to me",
        f"pull {direct} please",
        f"{indirect} {t}",
        f"how are we looking on {indirect}?",
        f"need the number for {direct}",
        f"status on {direct}",
        f"check {direct} and call it",
        f"{direct}? short version",
        f"just the {direct}",
        f"what do you show for {indirect}",
        f"for my notes, {direct}",
        f"report {direct} for me",
        f"{direct}, no extra detail",
        f"I only need {direct}",
        f"does {indirect} look stable",
        f"what's the read on {direct}",
        f"one-line update: {direct}",
        f"{direct} check",
        f"{direct} value please",
    ]
    line = rng.choice(styles)

    if explicit_pr:
        wrappers = [
            f"on {rover}, {line}",
            f"{rover} telemetry, {line}",
            f"for {rover}: {line}",
            f"{line} on {rover}",
            f"PR check - {line}",
            f"pressurized rover only: {line}",
        ]
        line = rng.choice(wrappers)

    if rng.random() < 0.25:
        line = f"{rng.choice(['hey', 'ok', 'copy this', 'real quick', 'yo'])}, {line}"

    line = clean(line)
    if not line.endswith(("?", ".")):
        line += rng.choice(["", ".", "?"])
    return maybe_fragment(line, rng)


def build_set_line(
    metric: str, state: str, rng: random.Random, explicit_pr: bool
) -> str:
    target = rng.choice(SET_TARGETS[metric])
    action = "on" if state == "on" else "off"
    t = rng.choice(TIME_BITS)
    rover = rng.choice(ROVER_REFERENCES)

    styles = [
        f"turn {target} {action}",
        f"set {target} to {action}",
        f"switch {target} {action}",
        f"put {target} {action}",
        f"I need {target} {action}",
        f"{target} {action}, please",
        f"make it {action} for {target}",
        f"keep {target} {action}",
        f"{target} goes {action} {t}",
        f"can you move {target} {action}",
        f"{target}: {action}",
        f"apply {action} on {target}",
        f"toggle {target} {action}",
        f"{action} on the {target}",
        f"set command - {target} {action}",
    ]

    line = rng.choice(styles)
    if explicit_pr:
        line = rng.choice(
            [
                f"on {rover}, {line}",
                f"for {rover}: {line}",
                f"PR command, {line}",
                f"{line} on the pressurized rover",
            ]
        )

    if rng.random() < 0.2:
        line = f"{rng.choice(['before we roll', 'next leg', 'copy', 'quick change'])}, {line}"

    line = clean(line)
    if not line.endswith(("?", ".")):
        line += rng.choice(["", ".", "?"])
    return maybe_fragment(line, rng)


def generate_lines(intent: str, n: int) -> list[str]:
    mode, metric, state = split_intent(intent)
    rng = random.Random(f"freeform::{intent}::v2")
    out: list[str] = []
    seen: set[str] = set()
    openings: dict[str, int] = {}

    explicit_targets = int(n * 0.38)
    defaults_targets = int(n * 0.38)
    explicit_count = 0
    default_count = 0
    tries = 0

    while len(out) < n and tries < n * 500:
        tries += 1
        if explicit_count < explicit_targets:
            explicit = True
        elif default_count < defaults_targets:
            explicit = False
        else:
            explicit = rng.random() < 0.5

        if mode == "get":
            candidate = build_get_line(metric, rng, explicit)
        else:
            candidate = build_set_line(metric, state or "on", rng, explicit)

        key = candidate.strip().lower()
        if not key or key in seen:
            continue

        okey = opening_key(candidate)
        if openings.get(okey, 0) >= 2:
            continue

        if len(re.findall(r"[a-z0-9']+", candidate.lower())) < 3:
            continue

        seen.add(key)
        openings[okey] = openings.get(okey, 0) + 1
        out.append(candidate)
        if explicit:
            explicit_count += 1
        else:
            default_count += 1

    if len(out) < n:
        raise RuntimeError(f"Could not generate {n} lines for {intent}, got {len(out)}")
    return out


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    intents = [i for i in manifest["intents"] if "_eva1" not in i and "_eva2" not in i]
    processed = 0
    for intent in intents:
        path = INTENTS_DIR / f"{intent}.txt"
        lines = generate_lines(intent, TARGET_LINES)
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        processed += 1
    print(f"rewrote {processed} PR intent files")


if __name__ == "__main__":
    main()
