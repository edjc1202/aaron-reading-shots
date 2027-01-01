"""Grow dict.json so that a long press finds a meaning for (almost) every word in the passages.
usage (from the repo root): python3 src/dict_build.py [--write]
Needs: pip install lemminflect
1. adds the hand-written words in src/dict_words.txt and the names in src/dict_names.txt
2. for every word form in the passage banks whose base word is already in the dictionary
   (or in some passage's word cards), adds that form, so "logs" finds "log"
3. prints the words that still have no meaning (add them to dict_words.txt and run again)
"""
import json, re, sys, glob, unicodedata, collections
from lemminflect import getLemma, getInflection

POS = {'n': 'noun', 'v': 'verb', 'adj': 'adjective', 'adv': 'adverb', 'other': 'other'}
UPOS = {'noun': 'NOUN', 'verb': 'VERB', 'adjective': 'ADJ', 'adverb': 'ADV'}
OK = {'NOUN': ('noun', 'verb'), 'VERB': ('verb', 'noun'), 'ADJ': ('adjective',), 'ADV': ('adverb', 'adjective')}   # a base word of this kind may explain the form


def lemmas(k):
    out = []
    for up in OK:
        for l in getLemma(k, upos=up):
            if l != k: out.append((up, l))
    if k.endswith('ily'): out.append(('ADV', k[:-3] + 'y'))
    if k.endswith('ly'): out.append(('ADV', k[:-2]))
    return out


def fits(e, up):
    p = e.get('pos')
    return p not in UPOS or p in OK[up]
TOK = r"[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ']*"
MONTHS = 'January February March April May June July August September October November December'.split()
ORD = 'first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split()
PAT = {
    'country': ('{W} is a country.', '나라 이름'),
    'place': ('{W} is the name of a place.', '장소 이름'),
    'kingdom': ('{W} was a kingdom in Korea long ago.', '옛 한국의 나라'),
    'person': ("{W} is a person's name.", '사람 이름'),
    'group': ('{W} is the name of a company, a team, or a group.', '회사·팀·단체 이름'),
    'day': ('{W} is a day of the week.', '요일'),
}

PATCH = [
    ('park', 'A park is a green place where people walk and play. To park a car means to stop it and leave it there.', ''),
    ('ring', 'A ring is a circle shape. To ring means to make the sound of a bell.', 'rang rung rings ringing'),
    ('circle', 'A circle is a round shape. To circle means to go around and around.', ''),
    ('figure', 'A figure is the shape of a person or an animal. To figure out means to understand.', ''),
    ('lie', 'To lie means to be flat on something, like a bed. To lie can also mean to say something that is not true.', ''),
    ('cook', 'To cook means to make food hot and ready to eat. A cook is a person who makes food.', ''),
    ('show', 'To show means to let someone see something. A show is something fun to watch.', ''),
    ('face', 'Your face is the front of your head. To face something means to look toward it or to meet it.', ''),
    ('close', 'Close means near. To close means to shut.', 'closes closed closing'),
    ('light', 'Light lets us see. Light also means not heavy.', 'lighter lightest'),
    ('fair', 'Fair means right and the same for everyone. A fair is also an event with games and shows.', 'fairly'),
    ('kind', 'Kind means nice and caring. A kind is also a type of something.', 'kindly kinder kindest'),
    ('forward', 'Forward means to the front. In basketball, a forward is a player who plays near the basket.', 'forwards'),    ('chip', 'A chip is a small, thin piece of something, like wood or potato. A computer chip is a tiny part that makes a computer work.', ''),
    ('board', 'A board is a flat, thin piece of wood, plastic, or something hard. A game board is what you play a game on.', ''),
    ('event', 'An event is something that happens, like a party or a sports game.', ''),
    ('free', 'Free means you can do what you want, or it costs no money. A free throw is a shot no one can block.', ''),
    ('fresh', 'Fresh means new or clean. Fresh water is not salty.', ''),
    ('goal', 'A goal is something you want to do. In sports, a goal is where you put the ball to score.', ''),
    ('knight', "A knight is a chess piece shaped like a horse's head. Long ago, a knight was a soldier on a horse. Knight is also a family name.", ''),
    ('meet', 'To meet means to see and talk to someone. A meet is also a sports event with races.', 'met meets meeting'),
    ('net', 'A net is made of string with many holes. A basketball net hangs under the hoop.', ''),
    ('pole', 'A pole is a long, thin stick. The North Pole and the South Pole are the top and the bottom of the Earth.', ''),
    ('quarter', 'A quarter is one of four equal parts. A basketball game has four quarters.', ''),
    ('queen', 'A queen is a woman who rules a country, or the wife of a king. In chess, the queen is the strongest piece.', ''),
    ('relay', 'A relay is when people take turns to pass something on. In a relay race, team members take turns running.', ''),
    ('score', 'A score is the number of points in a game. To score means to get a point.', ''),
    ('shoot', 'To shoot means to send something out fast, like an arrow or a ball. In basketball, to shoot is to throw the ball at the basket.', ''),
    ('square', 'A square is a shape with four equal sides. A square is also an open place in a city.', ''),
    ('tie', 'To tie means to join with a knot. To tie a game means that both teams have the same score.', ''),
]


def norm(w):
    w = unicodedata.normalize('NFD', str(w).lower())
    w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r"'s$|'$", '', re.sub(r"[^a-z']", '', w))


def basic_words():
    m = re.search(r"const BASIC_WORDS = new Set\('([^']+)'", open('index.html').read())
    return set(m.group(1).split()) if m else set()


def main(write):
    d = json.load(open('dict.json'))
    own = {}                                    # form -> entry
    for e in d:
        for f in (e.get('forms') or []) + [e['word']]:
            own[norm(f)] = e                    # the page also lets a later entry win
    for e in d:
        if e['word'] == 'leaf' and 'leave' in e['forms']: e['forms'].remove('leave')
    BASIC = basic_words()
    # words that were in the dictionary with one narrow meaning: say both common meanings
    for word, en, forms in PATCH:
        e = own[word]; e['en'] = en; e['pos'] = ''              # two meanings: no part-of-speech label
        for f in forms.split():
            if f not in own: e['forms'].append(f); own[f] = e
    added = 0

    def put(word, pos, en, ko, forms):
        nonlocal added
        k = norm(word)
        if k in own:
            print('  skip (already there):', word); return
        e = {'word': word, 'forms': [], 'pos': pos, 'en': en, 'ko': ko}
        for f in [word] + forms:
            f = f.strip()
            if f and norm(f) not in own and norm(f) not in BASIC:
                e['forms'].append(f.lower()); own[norm(f)] = e
        d.append(e); added += 1

    for line in open('src/dict_words.txt', encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'): continue
        p = line.split('|'); assert len(p) in (4, 5), line
        word, pos, en, ko = p[0], POS[p[1]], p[2], p[3]
        forms = p[4].split(',') if len(p) == 5 and p[4] else []
        if pos in ('noun', 'verb') or (pos == 'adjective' and len(word) <= 6 and not word.endswith(('ed', 'ing', 'y'))):
            for tag in {'noun': ['NNS'], 'verb': ['VBD', 'VBG', 'VBZ', 'VBN'], 'adjective': ['JJR', 'JJS']}[pos]:
                forms += [v for v in getInflection(word, tag=tag) if v.isalpha()]
        put(word, pos, en, ko, forms)

    for line in open('src/dict_names.txt', encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#'): continue
        if line.startswith('='):
            fs, en, ko = [x.strip() for x in line[1:].split('|')]
            fs = fs.split(','); put(fs[0], 'name', en, ko, fs[1:]); continue
        kind, names = line.split(':', 1)
        for n in names.split():
            if kind == 'month':
                i = MONTHS.index(n); put(n, 'name', f'{n} is the {ORD[i]} month of the year.', f'{i+1}월', [])
            elif kind == 'nat':
                n, place = n.split('='); the = 'the ' if place in ('Netherlands', 'Philippines') else ''
                put(n, 'name', f'{n} means from {the}{place}. It can also mean the people or the language of {the}{place}.', f'{place}의, {place} 사람', [])
            else:
                en, ko = PAT[kind]; put(n, 'name', en.replace('{W}', n), ko, [])

    # every word form used in the passages
    P = []
    for f in sorted(glob.glob('bank*.json')) + ['reserve_pool.json']:
        L = json.load(open(f)); P += L if isinstance(L, list) else L.get('passages', [])
    cards = {}                                  # form -> word card of some passage
    for p in P:
        for g in p.get('glossary', []):
            for f in (g.get('forms') or []) + [g['word']]: cards.setdefault(norm(f), g)
    linked = 0; copied = 0; left = collections.Counter(); where = {}
    for p in P:
        mine = {norm(f) for g in p.get('glossary', []) for f in (g.get('forms') or []) + [g['word']]}
        for para in p['paragraphs']:
            for s in (para if isinstance(para, list) else [para]):
                for w in re.findall(TOK, s):
                    k = norm(w)
                    if len(k) < 2 or k in mine or k in own or k in BASIC or any(l in BASIC for _, l in lemmas(k)): continue
                    hit = None
                    for up, l in lemmas(k):
                        e = own.get(l)
                        if e and not hit and fits(e, up): hit = e
                    if hit:
                        hit.setdefault('forms', []).append(k); hit.setdefault('_l', []).append(k); own[k] = hit; linked += 1; continue
                    g = cards.get(k)
                    if not g:
                        for up, l in lemmas(k):
                            c = cards.get(l)
                            if c and not g and fits(c, up): g = c
                    if g:
                        e = {'word': g['word'], 'forms': sorted({norm(x) for x in (g.get('forms') or []) + [g['word']]} | {k}), 'pos': g.get('pos', ''), 'en': g['en'], 'ko': g.get('ko', '')}
                        for f in e['forms']: own.setdefault(f, e)
                        if '--audit' in sys.argv: print('CARD', k, '->', g['word'], '|', g['en'][:60])
                        d.append(e); copied += 1; continue
                    left[k] += 1; where.setdefault(k, p['id'])
    if "--audit" in sys.argv:
        for e in d:
            if e.get("_l"): print("LINK", e["word"], e.get("pos"), "<-", " ".join(e["_l"]))
    for e in d: e.pop("_l", None)
    print(f'new words {added}, forms linked to a base word {linked}, word cards copied {copied}, entries now {len(d)}')
    print(f'still no meaning: {len(left)}')
    for k in sorted(left): print('  ', k, where[k])
    if write:
        json.dump(d, open("dict.json", "w"), ensure_ascii=False, indent=1)
        print('dict.json written')


main('--write' in sys.argv)
