"""
FUNDAMENTALS - Human evaluation, and testing the judge

People are the reference, but they are slow and expensive. So use them where they count most:
  1. A person who knows the job labels 50 to 100 outputs as pass or fail, with a short reason.
  2. Run the LLM judge on the same outputs and compare.
  3. Improve the judge prompt until it agrees, then let it grade thousands.
  4. Go back regularly with a small sample, because the agent, the model and the users all change.

Do not measure the judge with accuracy only. If 9 of 10 outputs are good, a judge that ALWAYS says "pass" has 90%
accuracy and finds nothing. Look at both sides:
  * of the really BAD outputs, how many did it catch?
  * of the really GOOD outputs, how many did it accept?
Two people also disagree sometimes. Measure that too: do not expect a judge to agree
with people more than they agree with each other.
COHEN'S KAPPA is agreement with the lucky part removed: 0 = like guessing, 1 = perfect.

Read first:
  - Hamel Husain, using LLM-as-a-judge: https://hamel.dev/blog/posts/llm-judge/

Run:  python topics/04_can_you_trust_the_judge.py
"""
import _common  # noqa: F401

# 20 outputs: P = pass, F = fail
PERSON = "PPPPPPPPPPPPPPPPFFFF"
JUDGES = {
    "always says pass": "PPPPPPPPPPPPPPPPPPPP",
    "too strict": "PPPPPPPPPFFFFFFFFFFF",
    "careful": "PPPPPPPPPPPPPPPFFFFP",
}


def share(verdicts: str, truth: str, value: str) -> float:
    """Of all outputs where the person said `value`: how often did the judge say the same?"""
    picked = [v for v, t in zip(verdicts, truth) if t == value]
    return picked.count(value) / len(picked)


def kappa(a: str, b: str) -> float:
    n = len(a)
    agree = sum(x == y for x, y in zip(a, b)) / n
    lucky = sum((a.count(v) / n) * (b.count(v) / n) for v in "PF")
    return (agree - lucky) / (1 - lucky)


if __name__ == "__main__":
    print("judge            | accuracy | bad ones caught | good ones accepted | kappa")
    for name, verdicts in JUDGES.items():
        accuracy = sum(a == b for a, b in zip(verdicts, PERSON)) / len(PERSON)
        print(f"{name:16} | {accuracy:8.0%} | {share(verdicts, PERSON, 'F'):15.0%} | "
              f"{share(verdicts, PERSON, 'P'):18.0%} | {kappa(verdicts, PERSON):5.2f}")
    # "always says pass" beats "too strict" on accuracy, and it is completely useless.

# BREAK IT: change PERSON to 20 times "P". The function share crashes with a division by zero, and that is good: without
# a single bad example you cannot know if a judge finds bad ones. Collect failures, they are valuable.
