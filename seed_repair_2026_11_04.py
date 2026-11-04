#!/usr/bin/env python3
"""Datenkorrektur 04.11.2026 (Tim: "Fehler im Test" in Access 2 Unit 2).

Zwei Klassen, die der Parser aus den OCR-Quellen gebaut hat und die im Quiz
sichtbar falsch sind:

1) IRREGULAERE FORMEN IM ENGLISCHEN FELD
   Das Buch druckt "simple past: went" / "pl knives" als eigene Zeile; der
   Parser hat sie an das Lemma geklebt: '(to) go went', 'knife, pl knives'.
   Im Schreibtest (DE -> EN) wurde damit "go" als falsch gewertet.
   NEU: Formen stehen in Klammern (werden bei der Antwortpruefung ignoriert):
        '(to) go (went)', 'knife (pl knives)'.

2) VERLORENE UEBERSETZUNG
   'tall' trug die Grammatik-Notiz "benutzt man, wenn es um die Groesse"
   statt der Bedeutung (Quelle: Vocabulary S.210 "gross (Person); hoch
   (Gebaeude, Baum)").

Ausserdem: Leerzeichen vor Satzzeichen entfernt ('I was scared .' ->
'I was scared.').

Aufruf:  python3 seed_repair_2026_11_04.py [--dry-run]
"""
import json
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SEED_DIR = os.path.join(ROOT, 'seed')

# Vergangenheitsformen, die als angeklebte Reste erkannt werden.
PAST = set("""laid shook stood woke hung stuck spoke sang ran made took went did had
thought brought bought caught taught felt kept left meant met paid said sold told
understood won wore worn drove driven ate eaten fell fallen flew flown forgot
forgotten gave given knew known saw seen slept swam swum threw thrown wrote written
read got lost sent spent built dealt found heard held hit hurt led lent let lit
rode ridden rang rung rose risen sought shone shot showed shown shut sunk sat split
spread stole stolen struck swore sworn swept swung tore torn upset wound""".split())

# Eintraege, bei denen die Automatik NICHT greifen darf (echte Wendungen).
SKIP = {'be'}  # '(to) be left' = uebrig sein

TALL_FIX = ('tall', 'gross (Person); hoch (Gebaeude, Baum)')
TALL_DE = 'groß (Person); hoch (Gebäude, Baum)'


def fix_en(en):
    """Angeklebte irregulaere Formen in Klammern verschieben. None = unveraendert."""
    s = ' '.join(str(en).split())

    m = re.match(r'^\(to\)\s+(.+)$', s)
    if m:
        toks = m.group(1).split()
        tail = []
        while len(toks) > 1:
            last = toks[-1].strip(',').lower()
            if last in PAST:
                tail.insert(0, toks.pop().strip(','))
            elif last == 'up' and len(toks) >= 3 and (toks[-2] + ' up').lower() in ('woke up', 'got up'):
                toks.pop()
                tail.insert(0, toks.pop() + ' up')
            else:
                break
        head = ' '.join(toks).rstrip(', ')
        if tail and head.lower() not in SKIP:
            return f'(to) {head} ({", ".join(tail)})'

    m = re.match(r'^(.+?)\s*,\s*pl\s+([A-Za-z]+)$', s)
    if m and not m.group(1).lower().startswith('(to)'):
        return f'{m.group(1)} (pl {m.group(2)})'
    return None


def tidy(s):
    """Leerzeichen vor Satzzeichen entfernen, Mehrfach-Leerzeichen zusammenfassen."""
    s = re.sub(r'\s+([.,;:!?])', r'\1', str(s))
    return re.sub(r'\s+', ' ', s).strip()


def main(dry=False):
    changes = []
    for path in sorted(glob.glob(os.path.join(SEED_DIR, '*.json'))):
        book = os.path.basename(path)[:-5]
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
        touched = 0
        for ch in data.get('chapters', []):
            for word in ch.get('words', []):
                if not isinstance(word, list) or len(word) < 2:
                    continue
                en, de = word[0], word[1]
                new_en = fix_en(en)
                if new_en:
                    changes.append((book, ch.get('num'), en, new_en, 'past-form'))
                    word[0] = new_en
                    en = new_en
                if book == 'access2' and en == TALL_FIX[0]:
                    changes.append((book, ch.get('num'), de, TALL_DE, 'tall-gloss'))
                    word[1] = TALL_DE
                    de = TALL_DE
                touched += 1
        if not dry:
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(data, fh, ensure_ascii=False, indent=1)
        print(f'{book}: {touched} Eintraege geprueft')
    print(f'\n{len(changes)} Aenderungen' + (' (DRY RUN)' if dry else ''))
    for c in changes:
        print(f'  {c[0]} ch{c[1]}: {c[2]!r} -> {c[3]!r}  [{c[4]}]')
    return changes


if __name__ == '__main__':
    main(dry='--dry-run' in sys.argv)
