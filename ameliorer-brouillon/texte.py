"""Ne jamais perdre un mot : mettre à l'abri ce qui doit rester exact, puis tout remettre.

Avant l'appel, les secrets, blocs de code, pièces jointes et emplacements {{variable}} deviennent des repères ⟦…⟧.
Après l'appel, chaque repère reprend son contenu exact. Un repère oublié par le modèle est
rajouté à la fin : on répare, on ne refuse pas.
"""
from __future__ import annotations

import re
import unicodedata
from typing import NamedTuple


class Repere(NamedTuple):
    nom: str        # BLOC1, PIECE2, VARIABLE1, LIEN1, SECRET1
    contenu: str    # texte exact, ne quitte jamais l'appareil pour un secret
    legende: str    # ce que le modèle a le droit de savoir


_BLOC = re.compile(r'```[\s\S]*?```|(?m:^)```[\s\S]*\Z')
_PIECE = re.compile(r'@(?:file|folder|url|git|image|tool|line|terminal|session|skill|agent):'
                    r'(?:(?:`[^`\n]+`|"[^"\n]+"|\'[^\'\n]+\')(?::\d+(?:-\d+)?)?|[^\s,;]+)'
                    r'|(?<![\w/])@(?:diff|staged)\b|⟦[^⟧\n]*⟧')
# Un emplacement de modèle de texte : {{nom}}, {{ client.ville }}, {{{html}}}, {{#si}}. Rendu au caractère près.
_VARIABLE = re.compile(r'\{\{\{[^{}\n]{1,160}\}\}\}|\{\{[^{}\n]{1,160}\}\}')
_LIEN = re.compile(r'https?://[^\s<>"«»]{80,}')
# Entre guillemets, ou un mot qui contient un chiffre ou un signe ailleurs qu'à la fin : « perdu ? » n'est pas un secret.
_VALEUR = (r'(?:"[^"\n]{4,}"|\'[^\'\n]{4,}\'|«[^»\n]{4,}»|`[^`\n]{4,}`'
           r'|(?=[^\s,;"«»`]*(?:\d|[#@$%&*!?+=/\\_][^\s,;.!?]))[^\s,;"«»`]{3,}[^\s,;"«»`.:)])')
_SECRETS = (
    re.compile(r'(?i)\b(?:mot de passe|password|passphrase|mdp)\s*(?::|=|\b(?:c[’\x27])?est\b(?!\s+trop\s+(?:court|long|faible|simple|complexe)\b))\s*([^\s,;.:!?«»"\x27`⟦⟧]{3,})'),
    re.compile(r'(?i)[?&](?:access_token|auth|token|key|api_key|password|signature|secret)=([^&#\s]+)'),
    re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|\Z)'),
    re.compile(r'(?<!\d)\d{8,10}:[\w-]{30,}'),
    re.compile(r'://[^/\s:@]+:([^/\s@]+)@'),
    re.compile(r'(?i)\b\w*[_-](?:password|passwd|pwd|secret|token|key)(?:_\w+)?["\']?\s*[=:]\s*["\']?([^\s"\'&,;]{6,})'),
    re.compile(r'(?<=À utiliser tel quel : )(?!⟦)[^\n]+'),
    re.compile(r'(?i)\b(?:cvv|cvc|cryptogramme)\b[^\d\n]{0,25}(\d{3,4})(?!\d)'),
    re.compile(r'\beyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}'),
    re.compile(r'\b(?:sk|pk|rk|ocgo|xai|gsk|pplx|r8|hf|ghp|gho|ghs|ghu|github_pat|glpat|xox[abprs]|npm|ntn|secret|whsec)[-_][\w-]{16,}'),
    re.compile(r'\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|\bAIza[\w-]{30,}'),
    re.compile(r'(?i)(?<=bearer )[\w.~+/=-]{12,}'),
    # « le mot de passe du disque c'est … » : quelques mots peuvent séparer le nom et la valeur.
    re.compile(r'(?i)\b(?:mots? de passe|mdp|password|passwd|passphrase|token|jeton|api[ _-]?key|cl[ée] (?:api|secr[èe]te|priv[ée]e)'
               r'|cvv|cvc|code secret)\b(?:[ ’\'][\wà-ÿ-]+){0,10}?[\s,]*(?::|=|\bc[’\']est\b|\best\b)[\s,:]*(' + _VALEUR + ')'),
    re.compile(r'(?i)(?<!max )\b(?:mots? de passe|mdp|password|passwd|passphrase|token|api[ _-]?key|cvv|cvc) (' + _VALEUR + ')'),
    re.compile(r'(?i)\bcode\b(?! +(?:postal|d[’\']erreur|erreur|APE|barres?|HTTP)\b)(?:[ ’\'][\wà-ÿ-]+){0,4}?\s*(?::|=|\bc[’\']est\b|\best\b)\s*(\d{4,10})\b'),
    re.compile(r'(?i)\b[A-Z]{2}\d{2}(?:[ \u00a0]?[A-Z0-9]{4}){3,7}(?:[ \u00a0]?[A-Z0-9]{1,3})?\b'),
    re.compile(r'(?<!\d)[12][ .]?\d{2}[ .]?(?:0[1-9]|1[0-2])[ .]?(?:\d{2}|2[AB])[ .]?\d{3}[ .]?\d{3}(?:[ .]?\d{2})?(?!\d)'),
)
_CARTE = re.compile(r'(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)')
_CARTE4 = re.compile(r'(?<!\d)(?=((?:\d{4}[ -]?){3}\d{4}(?!\d)|3[47]\d\d[ -]?\d{6}[ -]?\d{5}(?!\d)))')


def _luhn(numero: str) -> bool:
    chiffres = [int(c) for c in numero if c.isdigit()]
    total = sum(sum(divmod(c * 2, 10)) if i % 2 else c for i, c in enumerate(reversed(chiffres)))
    return 13 <= len(chiffres) <= 19 and total % 10 == 0 and (len(chiffres) != 14 or chiffres[0] == 3)


def _secrets(texte: str):
    """Portions secrètes, sans chevauchement, dans l'ordre du texte."""
    zones = []
    for motif in _SECRETS:
        for m in motif.finditer(texte):
            zones.append(m.span(1) if motif.groups else m.span())
    zones += [m.span(c.groups) for c in (_CARTE, _CARTE4) for m in c.finditer(texte) if _luhn(m.group(c.groups))]
    propres, fin = [], -1
    for debut, arret in sorted(zones):
        if debut >= fin:
            propres.append((debut, arret))
            fin = arret
        elif arret > fin:
            propres[-1] = (propres[-1][0], arret)
            fin = arret
    return propres


def voiler(texte: str) -> str:
    """Copie lisible sans aucun secret, pour une légende ou un extrait de conversation."""
    morceaux, fin = [], 0
    for debut, arret in _secrets(texte):
        if '⟦' in texte[debut:arret]:
            continue
        morceaux += [texte[fin:debut], '•••']
        fin = arret
    return ''.join(morceaux) + texte[fin:]


def abriter(texte: str) -> tuple[str, list[Repere]]:
    """Le texte à envoyer et ses repères. Un même contenu garde un même repère."""
    reperes: list[Repere] = []
    connus: dict[str, str] = {}

    def poser(genre: str, contenu: str, legende: str) -> str:
        cle = genre + contenu
        if cle not in connus:
            nom = f'{genre}{sum(r.nom.startswith(genre) for r in reperes) + 1}'
            connus[cle] = nom
            reperes.append(Repere(nom, contenu, legende))
        return f'⟦{connus[cle]}⟧'

    def bloc(m):
        contenu = m.group()
        lignes = contenu.strip('`').strip().splitlines()
        extrait = voiler(' / '.join(l.strip() for l in lignes[:6] if l.strip()))[:400]
        return poser('BLOC', contenu, f'bloc collé de {max(1, len(lignes))} ligne(s) : {extrait}')

    def piece(m):
        return poser('PIECE', m.group(), voiler(m.group())[:160])

    def lien(m):
        return poser('LIEN', m.group(), voiler(m.group())[:120] + '…')

    texte = _BLOC.sub(bloc, texte)
    # Une pièce déjà posée ci-dessus ne doit pas être prise pour un repère écrit par la personne.
    poses = {f'⟦{r.nom}⟧' for r in reperes}
    texte = _PIECE.sub(lambda m: m.group() if m.group() in poses else piece(m), texte)
    texte = _VARIABLE.sub(lambda m: poser('VARIABLE', m.group(), 'emplacement à remplir plus tard : ' + m.group().strip('{} ')[:80]), texte)
    texte = _LIEN.sub(lien, texte)
    morceaux, fin = [], 0
    for debut, arret in _secrets(texte):
        if '⟦' in texte[debut:arret]:
            continue
        morceaux += [texte[fin:debut], poser('SECRET', texte[debut:arret], 'information secrète, gardée sur l’appareil')]
        fin = arret
    envoye = ''.join(morceaux) + texte[fin:]
    for s in [r for r in reperes if r.nom.startswith('SECRET')]:
        envoye = envoye.replace(s.contenu, f'⟦{s.nom}⟧')
        reperes = [r._replace(legende=r.legende.replace(s.contenu, '•••')) for r in reperes]
    return envoye, reperes


def remettre(sortie: str, reperes: list[Repere]) -> str:
    # Chaque repère retrouve son contenu exact, en un seul passage : un contenu remis n'est jamais relu.
    par_nom, vus = {r.nom: r for r in reperes}, set()

    def un(m):
        nom = m[1].upper().replace('È', 'E') + m[2]
        r = par_nom.get(nom)
        if r is None:
            return '' if '⟦' in m[0] else m[0]
        if nom in vus and not nom.startswith(('SECRET', 'VARIABLE')):
            return '(déjà cité)'
        vus.add(nom)
        if not nom.startswith('BLOC'):
            return r.contenu
        avant = '' if m.start() == 0 or m.string[m.start() - 1] == '\n' else '\n'
        apres = '' if m.end() == len(m.string) or m.string[m.end()] == '\n' else '\n'
        return avant + r.contenu + apres

    sortie = re.sub(r'(?i)`?[⟦\[]\s*(BLOC|PI[EÈ]CE|VARIABLE|LIEN|SECRET)[ _-]?(\d+)\s*[⟧\]]`?', un, sortie)
    for r in reperes:
        if r.nom not in vus and (r.nom.startswith('SECRET') or r.contenu not in sortie):
            tete = {'SECRET': 'À utiliser tel quel : ', 'VARIABLE': 'Emplacement à garder tel quel : '}.get(re.sub(r'\d+$', '', r.nom), '')
            sortie = sortie.rstrip() + '\n\n' + tete + r.contenu
    return sortie


_EMBALLAGE = re.compile(r'^\s*\**\s*(?:voici|voilà|here is|here\'s)\b(?:[^\n:]{0,60}\b(?:prompt|version (?:améliorée|réécrite)|réécriture)\b[^\n:]{0,30})?\s*:\**\s*', re.I)


def nettoyer(sortie: str, original: str = '') -> str:
    """Ne garder que le prompt : ni réflexion, ni emballage, ni décor Markdown."""
    s = sortie
    if '</think' not in original:
        s = re.sub(r'(?is)<think(?:ing)?>.*?</think(?:ing)?>', '', s)
        s = re.sub(r'(?is)\A.*?</think(?:ing)?>', '', s)
    s = re.sub(r'<[|｜][^<>\n]{0,80}[|｜]>', '', s)
    s = re.sub(r'</?(?:prompt|demande|dictee|fil|reperes|exemple|source|version_precedente|defaut)\b[^<>\n]{0,80}>',
               lambda m: m[0] if m[0] in original else '', s).strip()
    s = _EMBALLAGE.sub('', s, count=1)
    entier = re.fullmatch(r'```[\w-]*\n([\s\S]*?)\n?```', s.strip())
    if entier and '```' not in entier.group(1):
        s = entier.group(1)
    if '**' not in original:
        s = re.sub(r'\*\*(?=\S)([^*\n]+?)\*\*', r'\1', s)
    if not re.search(r'(?m)^#{1,4} ', original):
        s = re.sub(r'(?m)^#{1,4} +', '', s)
    if '—' not in original:
        s = re.sub(r'(?<=[^\s—])[ \u00a0]+—[ \u00a0]+(?=\S)', ', ', s)
    s = re.sub(r'[ \t]+\n', '\n', s)
    s = re.sub(r'\n{3,}', '\n\n', s).strip()
    if len(s) > 1 and s[0] + s[-1] in ('""', '“”', '«»') and s[0] not in s[1:-1] and not original.lstrip().startswith(s[0]):
        s = s[1:-1].strip()
    return s


def _plat(s: str) -> str:
    return ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c))
