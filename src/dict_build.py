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
    ('tie', 'To tie means to join with a knot. To tie a game means that both teams have the same score.', ''),    ('line', 'A line is a long, thin mark. A line is also a row of people or things, or the route of a train.', ''),
    ('point', 'A point is one number of a score in a game. A point is also a sharp end, or one idea that someone is explaining.', ''),
    ('right', 'Right means correct. Right is also the side opposite to left. Right here means exactly here.', ''),
    ('run', 'To run means to move fast on your feet. A machine or a business can also run, which means it works.', ''),
    ('set', 'To set means to put something in a place. A set is also a group of things that go together.', ''),
    ('table', 'A table is a piece of furniture with a flat top. A table is also a chart with rows, like the periodic table.', ''),
    ('turn', 'To turn means to move around or change direction. To turn into something means to become it.', ''),
    ('track', 'A track is a path for running or for trains. To keep track means to remember and count.', ''),
    ('time', 'Time is what clocks measure. Times also means how many more, like five times bigger.', ''),
    ('iron', 'Iron is a strong, heavy metal. An iron is also a hot tool, like a waffle iron.', ''),
    ('raise', 'To raise means to lift something up or to make it bigger. To raise a child means to take care of the child.', ''),
    ('open', 'To open means to make something not closed. A shop opens when it starts to let people in.', ''),
    ('hold', 'To hold means to keep something in your hands or arms. To hold also means to have something inside.', ''),
    ('still', 'Still means even now. Still also means not moving.', ''),
    ('yet', 'Yet means but. Not yet means not at this time.', ''),
    ('even', 'Even shows that something is a surprise. Even also means flat or equal.', ''),
    ('hard', 'Hard means not soft. Hard also means not easy, or with lots of effort.', ''),
    ('base', 'A base is the bottom part of something. In science, a base is a substance that feels slippery, like soap.', ''),
    ('fan', 'A fan is a person who loves a team or a star. A fan is also a machine that blows air.', ''),
    ('letter', 'A letter is one of the ABCs, like A or B. A letter is also a message that you write and send to someone.', ''),
    ('club', 'A club is a group of people who do things together. A club is also a stick for hitting a ball in golf.', ''),
    ('match', 'To match means to be the same. A match is also a game between two players or teams.', ''),
    ('mean', 'To mean is to tell what a word or a sign is saying. Mean also means not kind.', ''),
    ('present', 'A present is a gift. The present also means now.', ''),
    ('second', 'Second means number two. A second is also a very short time. Sixty seconds make one minute.', ''),
    ('spring', 'Spring is the season when flowers start to grow. To spring means to jump up quickly.', ''),
    ('store', 'A store is a shop. To store means to keep something to use later.', ''),
    ('watch', 'To watch is to look at something for a while. A watch is also a small clock that you wear.', ''),
    ('wave', 'A wave is moving water in the sea. To wave means to move your hand to say hello or goodbye.', ''),
    ('work', 'To work means to do a job. If a thing works, it does what it should.', ''),
    ('bark', 'Bark is the hard skin of a tree. To bark is to make the loud sound a dog makes.', ''),
    ('plant', 'A plant is a living thing that grows in the ground. A plant is also a big factory.', ''),
    ('space', 'A space is an empty spot. Space is also where the stars and planets are.', ''),
    ('spot', 'A spot is a small mark or a place. To spot means to see or notice something.', ''),
    ('shot', 'A shot is a throw of the ball at the basket. A shot is also a try at something, or a photo.', ''),
    ('land', 'Land is the ground, not the sea. To land means to come down to the ground.', ''),
    ('fly', 'To fly means to move through the air. A fly is also a small insect.', ''),
    ('fit', 'To fit means to be the right size or to go together well. Fit also means healthy and strong.', ''),
    ('fall', 'To fall is to come down. Fall is also the season after summer.', ''),
    ('check', 'To check is to look again to be sure. In chess, check means the king is in danger.', ''),
    ('order', 'Order is when things are in the right line. An order is also something you ask for, or something you are told to do.', ''),
    ('cross', 'To cross is to go from one side to the other. A cross is also a shape like + or x.', ''),
    ('block', 'To block is to stop something from getting past. A block is also a hard piece of wood or stone.', ''),
    ('lead', 'To lead is to be in front or in charge. The lead is how far ahead a team is.', ''),
    ('rest', 'To rest means to stop and relax. The rest means what is left.', ''),
    ('save', 'To save is to keep something from being lost or hurt. To save money is to keep it for later.', ''),
    ('sign', 'A sign is something that shows or tells you something. To sign is to write your name.', ''),
    ('stick', 'A stick is a thin piece of wood. To stick means to stay on something, like glue.', ''),
    ('step', 'A step is one part of something that goes in order. A step is also one move of your foot.', ''),
    ('rock', 'A rock is a hard piece of stone. To rock means to move gently from side to side.', ''),
    ('note', 'A note is a few words written down. A note is also one sound in music.', ''),
    ('pass', 'To pass is to go by someone. In sports, to pass is to throw the ball to a teammate.', ''),
    ('play', 'To play is to have fun with a game or a sport. To play music is to make it with an instrument.', ''),
    ('head', 'Your head is the top part of your body. The head of a group is its leader.', ''),
    ('bank', 'A bank is a place that keeps money safe. A bank is also the land at the side of a river.', ''),
    ('pitch', 'To pitch a tent is to set it up. To pitch is also to throw a ball.', ''),
    ('slip', 'To slip means to slide and almost fall. To slip something somewhere means to put it there quietly.', ''),
    ('tip', 'A tip is the end of something, or a helpful idea. To tip over is to fall onto its side.', ''),
    ('hit', 'To hit is to touch something hard. A hit is also something that is very popular.', ''),
    ('court', 'A court is a place to play games like basketball. A court is also the place where a king or an emperor lives and works.', ''),
    ('around', "Around means on every side of something. Around also means about, like around ten o'clock.", ''),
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
    heads = {norm(e['word']): e for e in d}
    for e in d:                                 # a word that has its own entry is not also a form of another word ("evening" is not "even")
        for f in list(e.get('forms') or []):
            h = heads.get(norm(f))
            if h is not None and h is not e: e['forms'].remove(f); own[norm(f)] = h
    BASIC = basic_words()
    own['conclusion']['en'] = 'A conclusion is what you decide after thinking.'   # the old meaning gave away a quiz idiom
    # words that were in the dictionary with one narrow meaning: say both common meanings
    for word, en, forms in PATCH:
        if word not in own: print('  patch: no entry for', word); continue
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
