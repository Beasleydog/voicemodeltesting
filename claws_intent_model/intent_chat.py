import argparse
import json
from pathlib import Path

import joblib
import numpy as np
from scipy import sparse
from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parent


def load_artifacts(model_dir: Path):
    meta = json.loads((model_dir / "meta.json").read_text(encoding="utf-8"))
    encoder = SentenceTransformer(str(model_dir / "encoder"))
    clf = joblib.load(model_dir / "classifier.joblib")
    vectorizer_path = model_dir / "vectorizer.joblib"
    vectorizer = None
    if vectorizer_path.exists():
        vectorizer = joblib.load(vectorizer_path)
    return meta, encoder, clf, vectorizer


def probabilities(clf, emb):
    proba = clf.predict_proba(emb)
    if isinstance(proba, np.ndarray):
        if proba.ndim == 1:
            return proba.reshape(-1, 1)
        return proba

    cols = []
    for p in proba:
        if p.ndim == 1:
            cols.append(p)
        elif p.shape[1] == 1:
            cols.append(p[:, 0])
        else:
            cols.append(p[:, 1])
    return np.vstack(cols).T


def decode_intents(prob, intents, threshold, intent_thresholds=None):
    ranked_idx = np.argsort(prob)[::-1]
    selected = []
    for i, p in enumerate(prob):
        t = threshold
        if intent_thresholds and intents[i] in intent_thresholds:
            t = float(intent_thresholds[intents[i]])
        if p >= t:
            selected.append(i)

    if not selected:
        selected = [int(ranked_idx[0])]

    selected_intents = [intents[i] for i in selected]
    ranked_pairs = [(intents[i], float(prob[i])) for i in ranked_idx]
    return selected_intents, ranked_pairs


def likely_multi_intent_text(text: str) -> bool:
    t = text.lower()
    multi_cues = [
        " and ",
        " plus ",
        " also ",
        " then ",
        " while ",
        " as well as ",
        ",",
    ]
    hit = sum(1 for cue in multi_cues if cue in t)
    return hit >= 2


def hybrid_features(text: str, encoder, vectorizer):
    emb = encoder.encode([text], convert_to_numpy=True, normalize_embeddings=True)
    if vectorizer is None:
        return emb
    tfidf = vectorizer.transform([text])
    emb_sparse = sparse.csr_matrix(emb)
    return sparse.hstack([emb_sparse, tfidf], format="csr")


def predict(text, intents, threshold, encoder, clf, vectorizer=None):
    feat = hybrid_features(text, encoder, vectorizer)
    prob = probabilities(clf, feat)[0]
    intent_thresholds = None
    if isinstance(threshold, dict):
        intent_thresholds = threshold
        global_t = 0.5
    else:
        global_t = float(threshold)

    if intent_thresholds and likely_multi_intent_text(text):
        relaxed = {k: max(0.45, float(v) - 0.08) for k, v in intent_thresholds.items()}
        intent_thresholds = relaxed

    return decode_intents(prob, intents, global_t, intent_thresholds=intent_thresholds)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--model-dir",
        default=str(ROOT / "runs" / "final_model"),
        help="Path to final model directory containing meta.json, encoder/, classifier.joblib",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=6,
        help="Number of top scored intents to display",
    )
    args = parser.parse_args()

    model_dir = Path(args.model_dir)
    meta, encoder, clf, vectorizer = load_artifacts(model_dir)
    intents = meta["intents"]
    threshold = meta["threshold"]
    if isinstance(threshold, dict):
        shown = "per-intent"
    else:
        shown = f"{float(threshold):.3f}"

    print("Intent chat ready. Type a command, or 'exit' to quit.")
    print(f"Model: {model_dir}")
    print(f"Threshold: {shown}")

    while True:
        try:
            text = input("\nYou> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting.")
            break

        if not text:
            continue
        if text.lower() in {"exit", "quit", "q"}:
            print("Exiting.")
            break

        selected, ranked = predict(text, intents, threshold, encoder, clf, vectorizer)
        print("Predicted intents:")
        for intent in selected:
            print(f"- {intent}")

        print("Top scores:")
        for intent, score in ranked[: args.top_k]:
            mark = "*" if intent in selected else " "
            print(f"{mark} {intent}: {score:.4f}")


if __name__ == "__main__":
    main()
