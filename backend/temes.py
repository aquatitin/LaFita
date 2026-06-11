# Estructura de temes del temari del Cos Superior (subgrup A1).
#
# Títols ORIENTATIUS (abreujats) basats en la Resolució PRE/2423/2022, de 27 de
# juliol (DOGC núm. 8720). No són la transcripció literal del DOGC: revisa'ls i
# substitueix-los pel títol oficial complet quan vulguis.

TEMES_COMUNA = {
    1: "Marc constitucional: principis, drets i deures fonamentals",
    2: "Garanties dels drets i llibertats. El Tribunal Constitucional",
    3: "Les Corts Generals. El Govern de l'Estat",
    4: "El poder judicial. Organització judicial",
    5: "L'Estatut d'autonomia de Catalunya: naturalesa i contingut",
    6: "Institucions de la Generalitat: Parlament, President i Govern",
    7: "Altres institucions estatutàries (Síndic de Greuges, Sindicatura de Comptes...)",
    8: "Organització administrativa de la Generalitat. El sector públic institucional",
    9: "La Unió Europea: institucions i dret de la UE",
    10: "L'Administració local: règim i organització territorial",
    11: "Distribució de competències entre l'Estat i la Generalitat",
    12: "Fonts del dret. La llei i el reglament. La potestat reglamentària",
    13: "L'acte administratiu: concepte, elements, eficàcia i validesa",
    14: "El procediment administratiu comú: fases i terminis",
    15: "La revisió dels actes administratius. Els recursos administratius",
    16: "La jurisdicció contenciosa administrativa",
    17: "La responsabilitat patrimonial de les administracions públiques",
    18: "La potestat sancionadora i el procediment sancionador",
    19: "Els contractes del sector públic: principis i marc general",
    20: "Transparència, accés a la informació pública i bon govern",
    21: "Protecció de dades de caràcter personal",
    22: "Administració digital i relacions per mitjans electrònics",
    23: "Les hisendes públiques. Els ingressos públics",
    24: "El pressupost de la Generalitat: contingut i estructura",
    25: "Execució i control del pressupost. La Intervenció",
    26: "La funció pública: classes de personal i estructura",
    27: "Accés a l'ocupació pública. Selecció i provisió de llocs",
    28: "Drets i deures dels empleats públics. Carrera professional",
    29: "Situacions administratives i règim d'incompatibilitats",
    30: "Règim disciplinari del personal al servei de les administracions",
    31: "Polítiques d'igualtat de gènere. Plans d'igualtat",
    32: "Drets de les persones LGBTI+ i no-discriminació",
    33: "Prevenció de riscos laborals a l'Administració",
    34: "Polítiques de foment: subvencions i ajuts públics",
    35: "Delictes contra l'Administració pública",
}

TEMES_ESPECIFICA_GENERAL = {
    1: "La participació ciutadana: mecanismes i audiències públiques",
    2: "Govern obert: transparència, dades obertes i dret d'accés",
    3: "Planificació estratègica: el Pla de Govern",
    4: "Pressupostos orientats a resultats. Indicadors",
    5: "L'Agenda 2030 i els Objectius de Desenvolupament Sostenible",
    6: "Avaluació de les polítiques públiques",
    7: "Integritat institucional: ètica pública i bústia ètica",
    8: "La qualitat dels serveis públics: ISO, EFQM i CAF",
    9: "Les cartes de serveis",
    10: "Direcció pública: el directiu i el gestor públic",
    11: "Competències digitals dels empleats públics",
    12: "Treball col·laboratiu i gestió del coneixement",
    13: "L'Administració digital: model i principis",
    14: "Gestió documental, expedient electrònic i registre",
    15: "Identificació i signatura electrònica (idCAT...)",
    16: "Seguretat de la informació i protecció de dades",
    17: "Accés a l'ocupació pública: oferta i selecció",
    18: "Condicions de treball: jornada, permisos, conciliació i teletreball",
    19: "Situacions administratives i règim disciplinari. Personal laboral",
    20: "Retribucions i indemnitzacions per raó del servei",
    21: "Incompatibilitats del personal al servei de l'Administració",
    22: "Dret sindical: representació i negociació col·lectiva",
    23: "Els contractes del sector públic: objecte i prerrogatives",
    24: "Tipus de contractes. Regulació harmonitzada",
    25: "Les parts del contracte: òrgans i contractistes",
    26: "Preparació, publicitat i registre dels contractes",
    27: "Execució, modificació i extinció dels contractes",
    28: "Procediments d'adjudicació i recurs especial",
    29: "Racionalització tècnica de la contractació",
    30: "Les subvencions: procediments, reintegrament i control",
}

PARTS = {
    "comuna": {
        "nom": "Part comuna",
        "temes": TEMES_COMUNA,
    },
    "especifica_general": {
        "nom": "Part específica (opció general)",
        "temes": TEMES_ESPECIFICA_GENERAL,
    },
    "examen_real": {
        "nom": "Examen real",
        "temes": {},  # els exàmens reals s'organitzen per any, no per tema
    },
}


def temes_de(part: str) -> dict:
    return PARTS.get(part, {}).get("temes", {})
