"""Synthetic QQP-shaped CSV used ONLY to smoke-test the pipeline offline.
It is not real data and its numbers must never appear in the report."""
import random
import sys

random.seed(0)
topics = ["python", "aws", "cloud storage", "machine learning", "linux", "docker", "java", "sql", "networking", "excel",
          "football", "cooking rice", "learning english", "weight loss", "investing", "photography", "guitar", "chess"]
forms = ["How do I learn {t}?", "What is the best way to learn {t}?", "How can I get better at {t}?",
         "What are good resources for {t}?", "Is {t} hard to learn?", "Why is {t} so popular?",
         "How long does it take to master {t}?", "What should a beginner know about {t}?"]
groups = [[0, 1, 2], [3], [4], [5], [6], [7]]   # paraphrase groups among the forms
rows = []
for t in topics:
    for g in groups:
        for a in g:
            for b in g:
                if a < b:
                    rows.append((forms[a].format(t=t), forms[b].format(t=t), 1))
    for _ in range(6):
        a, b = random.sample(range(len(forms)), 2)
        same = any(a in g and b in g for g in groups)
        rows.append((forms[a].format(t=t), forms[b].format(t=t), int(same)))
    rows.append((forms[0].format(t=t).lower().rstrip("?"), forms[0].format(t=t), 1))
with open(sys.argv[1], "w") as f:
    f.write("question1,question2,is_duplicate\n")
    for a, b, l in rows:
        f.write(f"\"{a}\",\"{b}\",{l}\n")
print(len(rows), "rows")
