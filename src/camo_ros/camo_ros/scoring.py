"""Mission scoring: match confirmed detections to hidden ground truth, per class.

Pure Python (no ROS), so it can be unit-tested on its own.

Definitions
  * A *target* is a ground-truth object whose class is one of the trained classes (person, jeep, tank, tent, netting).
  * A *decoy* is an unlabelled object (deer, bear). Confirming one is a false alarm.
  * A detection is *located* when it lies within match_r metres of an unused target (greedy, closest pairs first).
  * It is *classified correctly* when, in addition, its predicted class equals the target's class.
"""
import math


def _name(class_names, k):
    return class_names[k] if 0 <= k < len(class_names) else f"class{k}"


def score_mission(found, gt, class_names, match_r=6.0):
    """found: list of dict(x, y, cls:int, conf). gt: list of dict(model, cls:str, x, y, camouflaged, role).
    Returns (summary dict, per-target/false-alarm rows for the CSV)."""
    targets = [g for g in gt if g.get("role", "target") == "target" and g["cls"] in class_names]
    decoys = [g for g in gt if g not in targets]

    # greedy one-to-one matching, closest pairs first
    pairs = sorted((math.hypot(f["x"] - g["x"], f["y"] - g["y"]), fi, gi)
                   for fi, f in enumerate(found) for gi, g in enumerate(targets))
    f_used, g_used, match = set(), set(), {}
    for d, fi, gi in pairs:
        if d >= match_r:
            break
        if fi in f_used or gi in g_used:
            continue
        f_used.add(fi); g_used.add(gi); match[gi] = (fi, d)

    rows, per_group = [], {}
    n_cls = len(class_names)
    confusion = {c: {**{p: 0 for p in class_names}, "missed": 0} for c in class_names}
    per_class = {c: dict(targets=0, located=0, correct=0, predicted=0, predicted_correct=0) for c in class_names}
    located = correct = 0
    for gi, g in enumerate(targets):
        tc = g["cls"]
        per_class[tc]["targets"] += 1
        key = "camouflaged" if g.get("camouflaged") else "plain (control)"
        grp = per_group.setdefault(key, [0, 0]); grp[1] += 1
        row = dict(target=g["model"], true_class=tc, camouflaged=g.get("camouflaged"), true_x=round(g["x"], 1),
                   true_y=round(g["y"], 1), detected="no", predicted_class="", class_correct="", error_m="", confidence="")
        if gi in match:
            fi, d = match[gi]; f = found[fi]
            pc = _name(class_names, f["cls"])
            ok = pc == tc
            located += 1; correct += int(ok); grp[0] += 1
            per_class[tc]["located"] += 1; per_class[tc]["correct"] += int(ok)
            confusion[tc][pc if pc in class_names else "missed"] += 1
            row.update(detected="yes", predicted_class=pc, class_correct="yes" if ok else "WRONG",
                       error_m=round(d, 2), confidence=round(f["conf"], 2))
        else:
            confusion[tc]["missed"] += 1
        rows.append(row)

    decoy_hits = 0
    false_alarms = 0
    for fi, f in enumerate(found):
        pc = _name(class_names, f["cls"])
        if pc in per_class:
            per_class[pc]["predicted"] += 1
        if fi in f_used:
            gi = next(g for g, (ff, _) in match.items() if ff == fi)
            if targets[gi]["cls"] == pc:
                per_class[pc]["predicted_correct"] += 1
            continue
        hit = next((g for g in decoys if math.hypot(f["x"] - g["x"], f["y"] - g["y"]) < match_r), None)
        decoy_hits += int(hit is not None); false_alarms += 1
        rows.append(dict(target="(decoy: %s)" % hit["model"] if hit else "(false alarm)", true_class=hit["cls"] if hit else "",
                         camouflaged="", true_x=round(f["x"], 1), true_y=round(f["y"], 1), detected="false alarm",
                         predicted_class=pc, class_correct="", error_m="", confidence=round(f["conf"], 2)))

    nt, nf = len(targets), len(found)
    summary = dict(
        n_targets=nt, n_decoys=len(decoys), n_found=nf,
        true_positives=located, false_positives=false_alarms, decoy_false_alarms=decoy_hits,
        class_correct=correct,
        recall=located / max(nt, 1), precision=located / max(nf, 1),
        class_accuracy=correct / max(located, 1),
        strict_recall=correct / max(nt, 1), strict_precision=correct / max(nf, 1),
        per_group=per_group, per_class=per_class, confusion=confusion)
    return summary, rows


def summary_lines(s, class_names):
    """Human-readable report lines for the log."""
    L = ["", "=" * 62, " MISSION REPORT", "=" * 62,
         f" targets in world        : {s['n_targets']}  (+ {s['n_decoys']} decoys)",
         f" located (position only) : {s['true_positives']}   recall {s['recall']:.0%}   precision {s['precision']:.0%}",
         f" class also correct      : {s['class_correct']}   strict recall {s['strict_recall']:.0%}   class accuracy {s['class_accuracy']:.0%}",
         f" false alarms            : {s['false_positives']}  (of which on decoys: {s['decoy_false_alarms']})"]
    for k, (h, n) in s["per_group"].items():
        L.append(f"   {k:16s}: {h}/{n} located")
    L.append(" per class (located / correct / targets):")
    for c in class_names:
        p = s["per_class"][c]
        L.append(f"   {c:10s}: {p['located']} / {p['correct']} / {p['targets']}")
    return L


def markdown_tables(s, class_names):
    """Per-class table and confusion matrix (rows = true class, columns = predicted class)."""
    md = ["## Per class", "", "| class | targets | located | right class | recall (position + class) | precision (of detections called this class) |",
          "| --- | --- | --- | --- | --- | --- |"]
    for c in class_names:
        p = s["per_class"][c]
        rec = f"{p['correct'] / p['targets']:.0%}" if p["targets"] else "-"
        prec = f"{p['predicted_correct'] / p['predicted']:.0%}" if p["predicted"] else "-"
        md.append(f"| {c} | {p['targets']} | {p['located']} | {p['correct']} | {rec} | {prec} |")
    cols = list(class_names) + ["missed"]
    md += ["", "## Confusion matrix (rows: true class, columns: predicted class)", "",
           "| true \\ predicted | " + " | ".join(cols) + " |", "| --- | " + " | ".join("---" for _ in cols) + " |"]
    for c in class_names:
        md.append(f"| {c} | " + " | ".join(str(s["confusion"][c][k]) for k in cols) + " |")
    return md
