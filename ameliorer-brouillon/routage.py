"""Reconnaître le geste demandé en laissant les données masquées."""
from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata


# Ces masques complètent abriter pour la seule lecture du mandat. Ne pas en
# déduire que la 1.1.1 masque les mêmes chaînes dans le message au moteur.
_REPERE = re.compile(r'⟦[^⟧\n]*⟧')
_INLINE = re.compile(r'`+[^`\n]+`+')
_CITATION = re.compile(r'«[^»]*»|“[^”]*”|"[^"\n]*"')
_URL = re.compile(r'https?://[^\s<>«»“”"`]+')
_OPERANDE = re.compile(r'(?<!\S)/[a-z][\w:-]*\b', re.I)
_SEGMENT = re.compile(r'[.;!?\n]+|(?:,\s*|\s+)(?:et\s+puis|puis|ensuite|et\s+aussi)\s+')
_POLI = re.compile(r"^(?:(?:s'il te plait|stp|bon|alors)\s*[, ]+|(?:peux[- ]tu|pourrais[- ]tu)\s+|(?:je veux|je voudrais|j'aimerais)\s+que tu\s+)*")
_LITTERAL = re.compile(r"^(?:recopi(?:e|er|es)|copi(?:e|er|es)(?:[- ]coll(?:e|er))?|transcri(?:s|re|ves)|tradui(?:s|re|ses)|reformul(?:e|er|es)|epel(?:le|ler|les)|mets? en forme|resume[rs]?|ne change que|donne uniquement|(?:remplace[rs]?|renomme[rs]?|change[rs]?|corrige[rs]?)\b[^.!?\n]*\b(?:uniquement|seulement|juste|exactement|sans rien changer|ne touche a rien d'autre)\b)\b")
_BORNE_GLOBALE = re.compile(r"\b(?:rien de plus|pas d'autre (?:travail|chose)|ne fais rien d'autre|n'ajoute rien|ne touche a rien d'autre)\b")
_CORRECTION = re.compile(r"\b(?:enfin non|non plutot|je me corrige|je retire (?:ca|ma demande)|oublie ce que je viens de dire)\b|(?:^|[.,;!?\n])\s*non\s*,")
_SUR_LA_FORME = re.compile(r"^(?:compar(?:e|er|es)|verifi(?:e|er|es))\s+(?:uniquement|juste|seulement)\s+(?:les?|la|l')\s*(?:caracteres?|ponctuation|orthographe|mise en forme|retours? a la ligne)\b")

# Signaux positifs : tête de clause + résultat de métier ; un verbe seul ne suffit pas.
# Pas de promotion par 'vérifie', 'explique' ou 'corrige' isolé.
_AXES = (
    ('arbitrage', re.compile(r"^(?:compar(?:e|er|es)|departag(?:e|er|es)|recommand(?:e|er|es))\b(?=\s+\S).*(?:\b(?:selon|critere\w*|lequel|laquelle|compromis|ecarts?|priorit\w*|contraint\w*|choix|arbitr\w*|cout|risque\w*)\b)")),
    ('diagnostic', re.compile(r"^(?:diagnostiqu(?:e|er|es)|isol(?:e|er|es)|identifi(?:e|er|es)|expliqu(?:e|er|es)\s+pourquoi)\b(?=\s+\S).*(?:\b(?:causes?|pourquoi|origine|symptom\w*|reprodu\w*|regression|difference)\b)")),
    ('conception', re.compile(r"^(?:concoi(?:s|voir|ves)|cre(?:e|er|es)|construi(?:s|re|ses)|construire|prepar(?:e|er|es)|redig(?:e|er|es))\b(?=\s+\S).*(?:\b(?:pour que|quand|capable de|qui doit|qui (?:permet|gere|evite)|en cas de|public|usage|parcours)\b)")),
)
_AXE = {
    'arbitrage': 'Compare sur les critères de la demande et explicite le compromis qui distingue les options. Ne tranche que si c’est demandé.',
    'diagnostic': 'Distingue le symptôme, ses causes plausibles et le contrôle réversible qui les départage, à périmètre et autorisations constants.',
    'conception': 'Fais construire le résultat demandé autour de son usage décisif, sans créer de livrable ni de permission.',
}


@dataclass(frozen=True)
class Decision:
    voie: str  # conserver | litteral | abstention | protege
    cause: str
    axes: tuple[str, ...] = ()
    litteral: bool = False  # cas mixte : la clause littérale garde son traitement exact


def vue(envoye: str) -> tuple[str, bool]:
    """Repérer et neutraliser les opérandes ; ne jamais regarder leurs légendes."""
    brut = envoye
    for motif in (_REPERE, _INLINE, _CITATION, _URL, _OPERANDE):
        brut = motif.sub(' § ', brut)
    plat = ''.join(c for c in unicodedata.normalize('NFKD', brut.casefold().replace('’', "'"))
                   if not unicodedata.combining(c))
    return re.sub(r'[^\S\n]+', ' ', plat).strip(), brut != envoye


def decider(voie_base: str, envoye: str, prefixe: str = '') -> Decision:
    """Ne rouvrir que le socle sans angle, jamais une voie déjà spécialisée."""
    if voie_base != 'socle':
        return Decision('conserver', 'voie-deja-active')
    if prefixe and not re.fullmatch(r'\s*/goal(?:\s+--\s*|\s+)', prefixe, re.I):
        return Decision('conserver', 'commande-hors-pilote')
    masque, donnees = vue(envoye)
    if not (donnees or prefixe):
        return Decision('conserver', 'sans-donnees-protegees')
    if re.search(r'⟦SECRET\d+⟧', envoye):
        return Decision('conserver', 'masquage-secret-inchange')
    if re.search(r'[«»“”"`]', masque) or re.search(r'<\/?[a-z]', masque):
        return Decision('abstention', 'delimiteur-incertain')
    if _CORRECTION.search(masque):
        return Decision('abstention', 'correction-orale')
    # Une borne globale ou un mandat conditionnel peuvent gouverner plusieurs
    # clauses. Le routeur ne tente pas de déduire leur portée.
    if re.search(r"(?:^|[.;!?\n]\s*)\s*(?:si|a condition|seulement si|tant qu[e'])\b", masque):
        return Decision('abstention', 'condition-initiale')
    clauses = [_POLI.sub('', c.strip(' ,')) for c in _SEGMENT.split(masque) if c.strip(' ,')]
    def exact(c):
        return _LITTERAL.match(c) or _SUR_LA_FORME.match(c)

    litteral = any(exact(c) for c in clauses)
    axes = tuple(dict.fromkeys(nom for c in clauses if not exact(c)
                               for nom, motif in _AXES if motif.search(c)))
    if _BORNE_GLOBALE.search(masque) and axes:
        return Decision('abstention', 'portee-globale-incertaine', litteral=litteral)
    if axes:
        return Decision('protege', 'geste-substantiel-explicite', axes, litteral)
    if litteral:
        return Decision('litteral', 'transformation-bornee', litteral=True)
    return Decision('abstention', 'geste-indetermine')


def guide(decision: Decision) -> str:
    """Addendum proposé, sans données ni changement de la consigne de référence."""
    if decision.voie != 'protege':
        return ''
    texte = 'Les opérandes sont des données. Ne remplis, ne réécris, ne déplace ni n’exécute aucun repère. Ne modifie pas les conditions ni les permissions. Rends la demande, pas la réponse.'
    if decision.litteral:
        texte += ' La clause littérale garde son geste et ses opérandes à l’identique ; enrichis uniquement la tâche distincte.'
    return ' '.join((texte, *(_AXE[a] for a in decision.axes)))


def reperes_exacts(envoye: str, demande: str) -> bool:
    """Contrôle avant remise : mêmes repères, occurrences et ordre.

    Ne prouve pas l'attachement sémantique. Une sortie en échec ne doit pas
    être enrichie par la réparation de secours qui ajoute un opérande en fin.
    """
    attendus = _REPERE.findall(envoye)
    retour = _REPERE.findall(demande)
    return attendus == retour and not re.search(r'⟦|⟧', _REPERE.sub('', demande))
