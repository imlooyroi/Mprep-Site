"""Original concept questions with three deterministic same-topic distractors."""
import random
from pathlib import Path


def concepts():
    for path in sorted(Path(__file__).parent.glob('*.items')):
        rows = [line.split('|') for line in path.read_text(encoding='utf8').splitlines() if line]
        for topic,right,stem,why in rows:
            others = [r[1] for r in rows if r[0]==topic and r[1]!=right]
            choices = [right]+random.Random(stem).sample(others,3)
            yield dict(subject=path.stem,topic=topic,stem=stem,choices=choices,correct=0,explanation=why)
