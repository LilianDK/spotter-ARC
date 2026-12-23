"""Suche in den Chunks einer Ausschreibung: nach Bedeutung (Embeddings) und nach Wörtern (BM25)."""
import math
import re
from collections import Counter

K1, B = 1.2, 0.75      # übliche BM25-Werte: Sättigung bei Wiederholungen, Ausgleich für lange Chunks
PARTIAL = 0.5          # Gewicht, wenn nur ein Teil eines zusammengesetzten Wortes passt
MIN_PARTIAL = 5        # kürzere Wörter müssen ganz übereinstimmen
RRF = 60               # üblicher Wert beim Zusammenführen zweier Ranglisten (Reciprocal Rank Fusion)

_STOPWORDS = frozenset(
    "aber alle allem allen aller alles als also am an auch auf aus bei beim bin bis bitte da dabei damit dann darf das dass dazu dem den denn der "
    "des die dies diese diesem diesen dieser dieses doch dort du durch ein eine einem einen einer eines er es etwas für gegen gibt hab habe haben "
    "hat hier ich ihr ihre ihrem ihren ihrer im in ins ist ja jede jedem jeden jeder jedes kann kein keine keinem keinen keiner können man mehr "
    "mein mir mit muss müssen nach nicht noch nur ob oder ohne sehr sein seine sich sie sind so soll sollen sollte steht über um und uns unser "
    "unter vom von vor war warum was welche welchem welchen welcher welches wenn wer werden wie wieso wir wird wo wurde zu zum zur "
    "the and for with what which".split())
_ENDINGS = re.compile(r"(?:ern|en|er|es|em|e|n|s)$")


def _stem(word: str) -> str:
    """Häufige Endungen entfernen, damit "Fristen" auch "Frist" findet."""
    return _ENDINGS.sub("", word) if len(word) > MIN_PARTIAL else word


def words(text: str) -> list[str]:
    text = re.sub(r"(?<=[^\W\d_])[-\u00ad]\s*\n\s*(?=[a-zäöüß])", "", text).replace("\u00ad", "")   # Silbentrennung am Zeilenende
    return [_stem(w) for w in re.findall(r"\d+(?:[.,]\d+)*|[^\W\d_]+", text.casefold()) if w not in _STOPWORDS]


def _weight(wanted: str, word: str) -> float:
    """1 bei gleichem Wort, weniger bei Wortteilen: "Haftung" passt auch zu "Haftungsobergrenze" und umgekehrt."""
    if wanted == word:
        return 1.0
    short, long = sorted((wanted, word), key=len)
    return PARTIAL if len(short) >= MIN_PARTIAL and short in long else 0.0


def by_words(texts: list[str], query: str) -> list[int]:
    """Positionen der Texte mit passenden Wörtern, beste zuerst."""
    counts = [Counter(words(t)) for t in texts]
    lengths = [sum(c.values()) for c in counts]
    average = sum(lengths) / len(lengths) if any(lengths) else 1
    vocabulary = set().union(*counts)
    scores = [0.0] * len(texts)
    for wanted in dict.fromkeys(words(query)):
        weights = {word: w for word in vocabulary if (w := _weight(wanted, word))}
        hits = [(i, sum(n * weights[word] for word, n in c.items() if word in weights)) for i, c in enumerate(counts)]
        hits = [(i, n) for i, n in hits if n]
        rarity = math.log(1 + (len(texts) - len(hits) + 0.5) / (len(hits) + 0.5))
        for i, n in hits:
            scores[i] += rarity * n * (K1 + 1) / (n + K1 * (1 - B + B * lengths[i] / average))
    return sorted((i for i, s in enumerate(scores) if s), key=lambda i: -scores[i])


def by_meaning(vectors: list, wanted) -> list[int]:
    """Positionen aller Texte nach Ähnlichkeit zur Frage. Die Vektoren haben die Länge 1, das Skalarprodukt genügt."""
    scores = [math.sumprod(v, wanted) for v in vectors]
    return sorted(range(len(scores)), key=lambda i: -scores[i])


def fuse(*rankings: tuple[float, list[int]]) -> list[int]:
    """Gewichtete Ranglisten [(Gewicht, Positionen)] zusammenführen: Was in mehreren weit oben steht, gewinnt."""
    scores: dict[int, float] = {}
    for weight, ranking in rankings:
        for position, i in enumerate(ranking):
            scores[i] = scores.get(i, 0) + weight / (RRF + position + 1)
    return sorted((i for i, s in scores.items() if s), key=lambda i: -scores[i])
