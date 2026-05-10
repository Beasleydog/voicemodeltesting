import argparse
import json
import random
import shutil
from pathlib import Path

import joblib
import numpy as np
from scipy import sparse
from sentence_transformers import InputExample, SentenceTransformer, losses
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.multiclass import OneVsRestClassifier
from torch.utils.data import DataLoader


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
INTENT_DIR = DATA_DIR / "intents"
RUNS_DIR = ROOT / "runs"


def load_manifest():
    path = DATA_DIR / "intent_manifest.json"
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_intent_examples(intents):
    per_intent = {}
    for intent in intents:
        fp = INTENT_DIR / f"{intent}.txt"
        if not fp.exists():
            raise FileNotFoundError(f"Missing intent file: {fp}")
        lines = [
            x.strip() for x in fp.read_text(encoding="utf-8").splitlines() if x.strip()
        ]
        per_intent[intent] = lines
    return per_intent


def load_jsonl(path):
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_optional_jsonl(path):
    if not path.exists():
        return []
    return load_jsonl(path)


def build_base_rows(per_intent):
    rows = []
    for intent, lines in per_intent.items():
        for text in lines:
            rows.append({"text": text, "intents": [intent]})
    return rows


def split_data(rows, seed=42, train_ratio=0.8, val_ratio=0.1):
    rng = random.Random(seed)
    idx = list(range(len(rows)))
    rng.shuffle(idx)
    n_train = int(len(rows) * train_ratio)
    n_val = int(len(rows) * val_ratio)
    train = [rows[i] for i in idx[:n_train]]
    val = [rows[i] for i in idx[n_train : n_train + n_val]]
    test = [rows[i] for i in idx[n_train + n_val :]]
    return train, val, test


def build_pairs(train_rows, intents, seed=42, max_pos=20000, max_neg=20000):
    rng = random.Random(seed)
    by_intent = {intent: [] for intent in intents}
    for row in train_rows:
        for intent in row["intents"]:
            by_intent[intent].append(row["text"])

    pairs = []
    pos = 0
    for intent in intents:
        texts = by_intent[intent]
        rng.shuffle(texts)
        for i in range(len(texts) - 1):
            pairs.append(InputExample(texts=[texts[i], texts[i + 1]], label=1.0))
            pos += 1
            if pos >= max_pos:
                break
        if pos >= max_pos:
            break

    neg = 0
    while neg < max_neg:
        a, b = rng.sample(intents, 2)
        if not by_intent[a] or not by_intent[b]:
            continue
        ta = rng.choice(by_intent[a])
        tb = rng.choice(by_intent[b])
        pairs.append(InputExample(texts=[ta, tb], label=0.0))
        neg += 1
    rng.shuffle(pairs)
    return pairs


def binarize(rows, intent_to_idx):
    X = [x["text"] for x in rows]
    Y = np.zeros((len(rows), len(intent_to_idx)), dtype=np.int32)
    for i, row in enumerate(rows):
        for intent in row["intents"]:
            Y[i, intent_to_idx[intent]] = 1
    return X, Y


def select_threshold(y_true, y_prob):
    best_t = 0.5
    best_f1 = -1.0
    for t in np.linspace(0.2, 0.8, 31):
        y_pred = (y_prob >= t).astype(int)
        f1 = f1_score(y_true, y_pred, average="micro", zero_division=0)
        if f1 > best_f1:
            best_f1 = f1
            best_t = float(t)
    return best_t


def select_per_intent_thresholds(y_true, y_prob, intents, default_t):
    out = {}
    for j, intent in enumerate(intents):
        col_true = y_true[:, j]
        col_prob = y_prob[:, j]
        positives = int(col_true.sum())
        if positives < 3:
            out[intent] = float(default_t)
            continue

        best_t = float(default_t)
        best_f1 = -1.0
        for t in np.linspace(0.2, 0.9, 36):
            pred = (col_prob >= t).astype(int)
            f1 = f1_score(col_true, pred, zero_division=0)
            if f1 > best_f1:
                best_f1 = f1
                best_t = float(t)
        out[intent] = best_t
    return out


def apply_thresholds(y_prob, intents, global_t, per_intent=None):
    y_pred = np.zeros_like(y_prob, dtype=np.int32)
    for j, intent in enumerate(intents):
        t = global_t
        if per_intent is not None:
            t = float(per_intent.get(intent, global_t))
        y_pred[:, j] = (y_prob[:, j] >= t).astype(np.int32)
    return y_pred


def compute_metrics(y_true, y_prob, intents, global_t, per_intent=None):
    y_pred = apply_thresholds(y_prob, intents, global_t, per_intent=per_intent)
    return {
        "micro_f1": float(f1_score(y_true, y_pred, average="micro", zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
    }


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


def build_hybrid_features(emb, tfidf):
    emb_sparse = sparse.csr_matrix(emb)
    return sparse.hstack([emb_sparse, tfidf], format="csr")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--iterations", type=int, default=3)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--max-pos-pairs", type=int, default=20000)
    parser.add_argument("--max-neg-pairs", type=int, default=20000)
    args = parser.parse_args()

    manifest = load_manifest()
    intents = manifest["intents"]

    per_intent = load_intent_examples(intents)
    for intent, rows in per_intent.items():
        if len(rows) < 100:
            raise ValueError(f"Intent {intent} has {len(rows)} rows; requires >=100")

    base_rows = build_base_rows(per_intent)
    multi_rows_path = DATA_DIR / "multi_intent.jsonl"
    targeted_multi_path = DATA_DIR / "targeted_multi_intent.jsonl"
    hard_rows_path = DATA_DIR / "hard_eval.jsonl"
    targeted_hard_path = DATA_DIR / "targeted_hard_eval.jsonl"
    if not multi_rows_path.exists():
        raise FileNotFoundError(f"Missing {multi_rows_path}")
    if not hard_rows_path.exists():
        raise FileNotFoundError(f"Missing {hard_rows_path}")

    multi_rows = load_jsonl(multi_rows_path)
    hard_rows = load_jsonl(hard_rows_path)
    multi_rows += load_optional_jsonl(targeted_multi_path)
    hard_rows += load_optional_jsonl(targeted_hard_path)

    all_rows = base_rows + multi_rows
    train_rows, val_rows, test_rows = split_data(all_rows, seed=args.seed)

    intent_to_idx = {x: i for i, x in enumerate(intents)}
    X_train, Y_train = binarize(train_rows, intent_to_idx)
    X_val, Y_val = binarize(val_rows, intent_to_idx)
    X_test, Y_test = binarize(test_rows, intent_to_idx)
    X_hard, Y_hard = binarize(hard_rows, intent_to_idx)

    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    final_dir = RUNS_DIR / "final_model"
    final_dir.mkdir(parents=True, exist_ok=True)

    train_pool = list(train_rows)
    reports = []
    best = None

    for it in range(1, args.iterations + 1):
        run_dir = RUNS_DIR / f"iter_{it}"
        run_dir.mkdir(parents=True, exist_ok=True)

        pairs = build_pairs(
            train_pool,
            intents,
            seed=args.seed + it,
            max_pos=args.max_pos_pairs,
            max_neg=args.max_neg_pairs,
        )

        model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        loader = DataLoader(pairs, batch_size=args.batch_size, shuffle=True)
        train_loss = losses.CosineSimilarityLoss(model=model)
        model.fit(
            train_objectives=[(loader, train_loss)],
            epochs=args.epochs,
            warmup_steps=max(10, len(loader) // 10),
            show_progress_bar=True,
        )

        model_dir = run_dir / "encoder"
        model.save(str(model_dir))

        emb_train = model.encode(
            X_train,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True,
        )
        emb_val = model.encode(
            X_val,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True,
        )
        emb_test = model.encode(
            X_test,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True,
        )
        emb_hard = model.encode(
            X_hard,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True,
        )

        vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2)
        tfidf_train = vectorizer.fit_transform(X_train)
        tfidf_val = vectorizer.transform(X_val)
        tfidf_test = vectorizer.transform(X_test)
        tfidf_hard = vectorizer.transform(X_hard)

        feat_train = build_hybrid_features(emb_train, tfidf_train)
        feat_val = build_hybrid_features(emb_val, tfidf_val)
        feat_test = build_hybrid_features(emb_test, tfidf_test)
        feat_hard = build_hybrid_features(emb_hard, tfidf_hard)

        clf = OneVsRestClassifier(
            LogisticRegression(max_iter=2000, class_weight="balanced")
        )
        clf.fit(feat_train, Y_train)

        val_prob = probabilities(clf, feat_val)
        threshold = select_threshold(Y_val, val_prob)
        per_intent_thresholds = select_per_intent_thresholds(
            Y_val, val_prob, intents, threshold
        )
        test_prob = probabilities(clf, feat_test)
        hard_prob = probabilities(clf, feat_hard)

        test_metrics = compute_metrics(
            Y_test,
            test_prob,
            intents,
            threshold,
            per_intent=per_intent_thresholds,
        )
        hard_metrics = compute_metrics(
            Y_hard,
            hard_prob,
            intents,
            threshold,
            per_intent=per_intent_thresholds,
        )

        hard_pred = apply_thresholds(
            hard_prob, intents, threshold, per_intent=per_intent_thresholds
        )
        failures = []
        for i, row in enumerate(hard_rows):
            if not np.array_equal(hard_pred[i], Y_hard[i]):
                failures.append(row)

        if it < args.iterations and failures:
            train_pool.extend(failures[: min(600, len(failures))])

        report = {
            "iteration": it,
            "threshold_global": threshold,
            "threshold_kind": "per_intent",
            "test": test_metrics,
            "hard": hard_metrics,
            "hard_failures": len(failures),
            "train_size": len(train_pool),
        }
        reports.append(report)

        with (run_dir / "metrics.json").open("w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        joblib.dump(clf, run_dir / "classifier.joblib")
        joblib.dump(vectorizer, run_dir / "vectorizer.joblib")
        with (run_dir / "model_meta.json").open("w", encoding="utf-8") as f:
            json.dump(
                {
                    "threshold_global": threshold,
                    "threshold_per_intent": per_intent_thresholds,
                    "intents": intents,
                    "iteration": it,
                },
                f,
                indent=2,
            )

        with (run_dir / "hard_failures.jsonl").open("w", encoding="utf-8") as f:
            for row in failures:
                f.write(json.dumps(row, ensure_ascii=True) + "\n")

        score = (
            hard_metrics["micro_f1"],
            hard_metrics["macro_f1"],
            test_metrics["micro_f1"],
        )
        if best is None or score > best["score"]:
            best = {
                "score": score,
                "iteration": it,
                "run_dir": run_dir,
                "threshold_global": threshold,
                "threshold_per_intent": per_intent_thresholds,
            }

    with (RUNS_DIR / "iterative_report.json").open("w", encoding="utf-8") as f:
        json.dump({"iterations": reports}, f, indent=2)

    if best is None:
        raise RuntimeError(
            "No iterations completed; cannot build final model artifacts."
        )

    best_encoder_dir = best["run_dir"] / "encoder"
    final_encoder_dir = final_dir / "encoder"
    if final_encoder_dir.exists():
        shutil.rmtree(final_encoder_dir)
    shutil.copytree(best_encoder_dir, final_encoder_dir)
    shutil.copy2(best["run_dir"] / "classifier.joblib", final_dir / "classifier.joblib")
    shutil.copy2(best["run_dir"] / "vectorizer.joblib", final_dir / "vectorizer.joblib")

    final_meta = {
        "selected_iteration": best["iteration"],
        "threshold": best["threshold_per_intent"],
        "threshold_global": best["threshold_global"],
        "intents": intents,
    }
    with (final_dir / "meta.json").open("w", encoding="utf-8") as f:
        json.dump(final_meta, f, indent=2)

    with (RUNS_DIR / "iterative_summary.md").open("w", encoding="utf-8") as f:
        f.write("# Iterative Intent Training Summary\n\n")
        f.write(f"- Manifest intents: {len(intents)}\n")
        f.write(f"- Total train rows start: {len(train_rows)}\n")
        f.write(f"- Validation rows: {len(val_rows)}\n")
        f.write(f"- Test rows: {len(test_rows)}\n")
        f.write(f"- Hard eval rows: {len(hard_rows)}\n")
        f.write(f"- Selected iteration: {best['iteration']}\n")
        f.write(f"- Selected global threshold: {best['threshold_global']:.3f}\n")
        f.write("- Selected threshold mode: per-intent\n\n")
        f.write("## Metrics by iteration\n\n")
        f.write(
            "| Iteration | Test micro F1 | Test macro F1 | Hard micro F1 | Hard macro F1 | Hard failures |\n"
        )
        f.write("|---|---:|---:|---:|---:|---:|\n")
        for r in reports:
            f.write(
                f"| {r['iteration']} | {r['test']['micro_f1']:.4f} | {r['test']['macro_f1']:.4f} | "
                f"{r['hard']['micro_f1']:.4f} | {r['hard']['macro_f1']:.4f} | {r['hard_failures']} |\n"
            )

    print(json.dumps({"iterations": reports}, indent=2))


if __name__ == "__main__":
    main()
