"""Règles métier du registre Barbe & Arabe-Barbe — un seul endroit, importé par tous les scripts.

    import sys; sys.path.insert(0, '/home/claude/registre/outils'); from regles import *

Chaque règle vient d'une décision de l'utilisateur (date entre crochets).
"""
import re, unicodedata, difflib

# --- Généralités -------------------------------------------------------------------------------
# [10/11] « Pour tout doute merci de ne pas impacter les modifications des fiches » :
#   une fiche n'est écrite que si la correspondance est certaine ; sinon un point « À vérifier ».
# [12/11] Seuls les champs vides sont complétés ; les propriétaires ne sont JAMAIS modifiés (ventes).
# [13/11] La SOREC fait référence pour l'orthographe (noms, parents, naisseurs), sauf noms très différents.
# [26/11] Pour la date de naissance, l'année suffit ; jour et mois sont un plus, leur absence n'est pas une anomalie.
# [26/11] Fusion de deux fiches : seulement si père, mère et père de la mère sont identiques, et après accord.
# [01/12] Lignées : naissances 2015 → aujourd'hui ; un cheval sans père NI mère est exclu du comptage.
# [01/12] FARAS : toujours saisir en MAJUSCULES.
# Concours dès 2 ans ; un étalon est approuvé à partir de 3 ans.
CHAMPS_JAMAIS_MODIFIES = {'proprietaire'}
EXCEPTIONS_GRAPHIE = {'FARAHE ABDELMJID'}   # conservé malgré la graphie SOREC FARAGH ABDELMAJID [20/10]

RACES = {'ARBE': 'Arabe-Barbe', 'ARABE-BARBE': 'Arabe-Barbe', 'BARBE': 'Barbe', 'AR': 'Pur-sang arabe'}
SUFFIXE_RACE = r'\s+(ARABE-BARBE|ARBE|BARBE|AR|PSA|PS|AA|SF|TF|R\.N\.C|CSM\*?|RNC\*?|ANGLO-ARABE|PUR SANG ARABE|ONC|TROTTEUR FRANCAIS|PUR SANG|DEMI-SANG)$'
CODES_NON_DECLARE = {'PT', 'FF', 'PF', 'FY', 'FT', 'FC'}   # [26/10] codes SOREC = parent/naisseur non déclaré : jamais enregistrés

def N(s):
    """Forme de comparaison : majuscules, sans accents ni guillemets, espaces et tirets normalisés."""
    s = unicodedata.normalize('NFD', str(s or '')).encode('ascii', 'ignore').decode().upper().replace('"', '').replace("''", '')
    return re.sub(r'\s+', ' ', re.sub(r'\s*-\s*', '-', s)).strip()

def split_race(s):
    """« FAHD AL ASSIL ARBE (29.3%) 2014 » → ('FAHD AL ASSIL', 'Arabe-Barbe', 29.3, 2014)."""
    t = (s or '').strip(); an = sang = None
    m = re.search(r'\s(\d{4})$', t)
    if m: an = int(m.group(1)); t = t[:m.start()]
    m = re.search(r'\s*\(([\d.,]+)\s*%\)$', t)
    if m: sang = float(m.group(1).replace(',', '.')); t = t[:m.start()]
    m = re.search(SUFFIXE_RACE, t); race = RACES.get(m.group(1), m.group(1)) if m else ''
    if m: t = t[:m.start()]
    if an and an < 1931: an = None          # 1927-1929 = dates par défaut de la SOREC [15/11]
    return N(t), race, sang, an

# --- Personnes (propriétaires, naisseurs) ---------------------------------------------------------
CIVILITES = r'^(MR|MME|MLLE|DR|DRV|DOCTR|DOCTEUR|ELVER|M\.)\.?\s+'   # [12/11] retirées
BOUZNIKA = {'Barbe': 'HARAS ROYAL DE BOUZNIKA CHEVAL DE BERBERIE',     # [19/11] sans guillemets
            'Arabe-Barbe': 'HARAS ROYAL DE BOUZNIKA PUR SANG ARABE'}

def personne(s, race=None):
    """Nettoie un nom de propriétaire / naisseur selon les règles du registre."""
    s = N(s).replace('« ', '').replace(' »', '')
    while re.match(CIVILITES, s): s = re.sub(CIVILITES, '', s)
    if s in CODES_NON_DECLARE: return ''
    if s == 'HN' or s.startswith('HN '): return 'HARAS ET JUMENTERIE DE MEKNES'   # [12/11]
    if s == 'GR' or s.startswith('GR '): return 'GARDE ROYALE'                      # [12/11]
    if 'BOUZNIKA' in s and s.startswith(('HR', 'HARAS ROYAL')):
        return BOUZNIKA.get(race, s if 'CHEVAL DE BERBERIE' in s or 'PUR SANG ARABE' in s else BOUZNIKA['Barbe'])
    if s == 'SOREC': return "SOCIETE ROYALE D'ENCOURAGEMENT DU CHEVAL"
    return s.strip()

def _canon(x):
    x = re.sub(r"\bM'HAMED\b|\bM HAMED\b|\bMHAMED\b", 'MOHAMED', x)            # [24/11] M'HAMED = M HAMED = MHAMED = MOHAMED
    return re.sub(r'^(STE|SOCIETE)\s+', '', x)                                  # [24/11] « STE » = même société

def _med(x, y):  # [24/11] MED = abréviation de MOHAMED / MOHAMMED
    return x == 'MED' and y.startswith('M') and y.endswith('ED') and len(y) > 4

def lev(a, b):
    p = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        c = [i]
        for j, cb in enumerate(b, 1): c.append(min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (ca != cb)))
        p = c
    return p[-1]

# Paires de mots proches mais désignant des personnes différentes (validées à la main le 16/11)
EXC = [('ASSAHLI','ASSOULI'),('ASSAHLI','ESSAHLY'),('ASSIOUI','ASSOULI'),('ATTAOUI','TANTAOUI'),('BADAOUI','BADDOURI'),('BARKAOUI','BARHTAOUI'),('BENSAID','BENSYAD'),('BENSYAD','BENAYADA'),('BOUDRAA','BOUTLAA'),('BOUHAFS','BOUHAJA'),('BOUHAFS','BOURASS'),('BOUIOUALA','BOUZQUALA'),('BOUMAHDI','BOUTAHRI'),('BOUNHIR','BOUNHIS'),('CHARIFI','LAARIFI'),('DAHMANI','RAHMANI'),('AAZOUZI','MAZOUZI'),('AAZOUZI','MAAZOUZI'),('MAZOUZI','MAAZOUZI'),('ABDELKARIM','ABDELMALIM'),('ABDERRAFI','ABDERRAHIM'),('KASBAOUI','KASSIOUI'),('MALOULI','MAZOUZI'),('ESSAIDI','ESSALMI'),('HAMDAOUI','HASNAOUI'),('HASNAOUI','MASNAOUI'),('ABDELHAK','ABDELLAH'),('BOUCHRA','BOUCHTA'),('KARAOUNI','KARDAOUI'),('KASSIOUI','KASSOUMI'),('MHAMMED','MOHAMED'),('LAARIFI','LAMRINI'),('LAHYANI','RAHMANI'),('MAHDAOUI','YAHYAOUI'),('MAHFOUD','MARHFOUR'),('MAISSAT','MOUISSAT'),('MOUMANE','LOUAMANE'),('MOUMANE','MOUTRANE'),('ABDELLAH','ABDELLALI'),('OTHMANI','RAHMANI'),('OUASSIL','OUASSOU'),('RABBANI','RAHMANI'),('RABBANI','RAMDANI'),('RAHMANI','RAMDANI'),('MHAMMED','MOHAMMED'),('ABDELHAQ','ABDELHADI'),('SABROUKI','SADDOUKI'),('SEGMANI','SLIMANI'),('ABDELHALIM','ABDELHAMID'),('ESSAHLY','ESSAHELY'),('BOUZIDI','BOUZAIDI'),('CHAABANI','CHAABANE'),('GHAZOINI','GHAZOUANI'),('MAZNAGUI','MEZNAGUI'),('SAIDI','SAYDI'),('ZAHRAOUI','YZAHRAOUI'),('MELLOUKI','MELOUKI'),('BOUCHNAFA','BOUCHENNAFA'),('AMMAR','AMMARI'),('GHALIB','GHALIB')]
_EXS = {frozenset(x) for x in EXC}

def meme_personne(a, b):
    """[16/11] Propriétaires / naisseurs qui ne diffèrent que de 1 ou 2 caractères = même personne."""
    a, b = _canon(personne(a)), _canon(personne(b))
    if a == b or sorted(a.split()) == sorted(b.split()): return True
    ta, tb = a.split(), b.split()
    if len(ta) == len(tb) and all(x == y or _med(x, y) or _med(y, x) for x, y in zip(ta, tb)): return True
    if lev(a, b) > 2: return False
    if len(ta) == len(tb) and any(x != y and frozenset((x, y)) in _EXS for x, y in zip(ta, tb)): return False
    return True

# --- Chevaux ---------------------------------------------------------------------------------------
# Lettre initiale du nom selon l'année de naissance (cycle SOREC de 17 lettres, G, I, P, U-Z sautées)
LETTRES = 'ABCDEFHJKLMNOQRST'
def lettre_annee(annee):
    return LETTRES[(int(annee) - 2009) % 17]

CONFUSIONS_LECTURE = [('Q', 'O'), ('I', 'J'), ('L', 'I'), ('0', 'O'), ('1', 'I'), ('11', 'II'), ('111', 'III'), ('U', 'V')]

def meme_nom_cheval(a, b, seuil=0.9):
    """Même cheval malgré une erreur de lecture (1 caractère sur un nom de plus de 4 lettres)."""
    a, b = N(a), N(b)
    return a == b or (len(a) > 4 and difflib.SequenceMatcher(None, a, b).ratio() >= seuil)

def suffixes_homonymes(nom):
    """[26/11] Un écart de parents peut cacher un homonyme suffixé : chercher aussi NOM I, II, III…"""
    return [nom] + [f'{nom} {r}' for r in ('I', 'II', 'III', 'IV', 'V')]

def mere_possible(produit_race, mere_race, mere_race_sorec=None):
    """[03/11] Une jument Barbe ne donne que des produits Barbe, sauf si la SOREC déclare la mère BARBE (mereRace)."""
    if mere_race_sorec: return True
    return not (produit_race == 'Arabe-Barbe' and mere_race == 'Barbe')

def ecart_age_ok(annee_produit, annee_parent, role):
    """Un parent a au moins 3 ans de plus que son produit ; une mère au plus 25 ans à la naissance."""
    if not annee_produit or not annee_parent: return True
    d = int(annee_produit) - int(annee_parent)
    return d >= 3 and (role != 'mere' or d <= 25)

# Juments JM (Jumenterie de Meknès) : plusieurs produits la même année possibles [05/11]
def jument_jm(nom): return N(nom).endswith(' JM') or N(nom).endswith('-JM')
