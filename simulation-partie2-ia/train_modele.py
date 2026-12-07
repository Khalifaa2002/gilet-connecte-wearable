"""Train and verify the linear SVM on synthetic pulse sequences."""
from pathlib import Path
import random
import sys

def dataset(seed, count):
    rng = random.Random(seed)
    for label in (-1, 1):
        for _ in range(count):
            base = rng.randint(58, 132)
            trend = rng.uniform(-5, 4.5)
            jump = rng.randint(22, 33) if label == 1 else 0
            onset = rng.randint(1, 4)
            window = [round(base + trend*i + rng.uniform(-2, 2) + jump*(i >= onset))
                      for i in range(5)]
            if min(window) >= 40 and max(window) <= 180:
                yield window, label

def features(w):
    steps = [b-a for a,b in zip(w,w[1:])]
    return max(steps)/20, (w[-1]-w[0])/20

def train(rows):
    rng = random.Random(341)
    weights = [0.0, 0.0]
    bias = 0.0
    for epoch in range(85):
        rng.shuffle(rows)
        lr = 0.018 / (1 + epoch / 25)
        for window, label in rows:
            x = features(window)
            margin = label * (sum(w*v for w,v in zip(weights,x)) + bias)
            weights = [(1-lr*0.012)*w + (lr*label*v if margin < 1 else 0)
                       for w,v in zip(weights,x)]
            if margin < 1:
                bias += lr*label
    return [float(f"{v:.8f}") for v in (*weights,bias)]

def main():
    train_rows = list(dataset(184, 500))
    test_rows = list(dataset(921, 500))
    trained_windows = {tuple(w) for w,_ in train_rows}
    test_rows = [(w,y) for w,y in test_rows if tuple(w) not in trained_windows]
    coef = train(train_rows)
    correct = 0
    for w,y in test_rows:
        step, delta = features(w)
        correct += (1 if coef[0]*step+coef[1]*delta+coef[2] >= 0 else -1) == y
    print(f"Train {len(train_rows)}, test {len(test_rows)} (no overlapping windows)")
    print(f"Synthetic test accuracy {correct}/{len(test_rows)} = {correct/len(test_rows):.2%}")
    print("SVM", coef)
    h = Path(__file__).with_name("modele_pouls.h")
    params = "constexpr float SVM_WEIGHTS[2] = {%0.8ff, %0.8ff};\nconstexpr float SVM_BIAS = %0.8ff;" % tuple(coef)
    before = h.read_text(encoding="utf-8")
    start = "// BEGIN GENERATED COEFFICIENTS\n"
    end = "\n// END GENERATED COEFFICIENTS"
    left, tail = before.split(start, 1)
    old, right = tail.split(end, 1)
    if "--write" in sys.argv:
        h.write_text(left + start + params + end + right, encoding="utf-8", newline="\n")
    else:
        assert old == params, "Run with --write to regenerate the model"

if __name__ == "__main__":
    main()
