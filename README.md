# Autoria de preguntes — Oposicions A1 (Generalitat de Catalunya)

Aplicació web **local** (un sol usuari, sense autenticació) per construir, revisar i
organitzar un banc de preguntes tipus test per a les oposicions del Cos Superior
d'Administració de la Generalitat de Catalunya (grup A1).

És una eina interna d'autoria: les preguntes s'exporten després cap a la web pública.

## Stack

- **Backend:** Python + FastAPI + SQLModel
- **Base de dades:** SQLite (`data/preguntes.db`, es crea sola en arrencar)
- **Frontend:** HTML + JavaScript vanilla + CSS (sense frameworks)

## Instal·lació

Necessites Python 3.10 o superior. Comprova-ho amb `python --version`
(o `py --version` a Windows).

### Windows amb VS Code, sense PowerShell (ordinador restringit)

Útil si no pots o no vols usar PowerShell. Tot es fa des de VS Code amb el
*Command Prompt* (cmd) i sense activar l'entorn (s'evita així la política
d'execució).

1. **File > Open Folder** i obre la carpeta del projecte.
2. **Terminal > New Terminal**. Si s'obre PowerShell, fes clic a la fletxa ⌄
   del costat del `+` i tria **Command Prompt**.
3. Comprova que tens Python amb `py --version`. Si torna a obrir la Microsoft
   Store, Python no està instal·lat de debò: instal·la'l des de
   [python.org](https://www.python.org/downloads/) amb l'opció *"for current
   user"* (no cal administrador), o demana-ho a IT si està bloquejat.
4. Crea l'entorn i arrenca cridant l'intèrpret del venv directament:

   ```bat
   py -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   .venv\Scripts\python -m uvicorn backend.main:app --reload
   ```

5. Obre **http://127.0.0.1:8000** al navegador. Per aturar el servidor,
   `Ctrl+C` al terminal.

> **Ruta massa llarga / OneDrive** — Si en instal·lar surt
> `OSError: [WinError 206] El nombre del archivo ... es demasiado largo`, és el
> límit de Windows de 260 caràcters per ruta. Passa sovint si el projecte és
> dins de OneDrive o de carpetes amb noms llargs. A més, tenir el `.venv` dins
> de OneDrive fa que se sincronitzin milers de fitxers i va lent. Solució: posa
> el venv en una ruta curta i **fora de OneDrive**, deixant el codi on és:
>
> ```bat
> py -m venv D:\fitaenv
> D:\fitaenv\Scripts\python -m pip install -r requirements.txt
> D:\fitaenv\Scripts\python -m uvicorn backend.main:app --reload
> ```
>
> Executa les dues últimes ordres des de la carpeta del projecte (perquè trobi
> `requirements.txt` i el mòdul `backend`). Si ja tens un `.venv` mig instal·lat,
> esborra'l abans amb `rmdir /s /q .venv` (cmd) o
> `Remove-Item -Recurse -Force .venv` (PowerShell).

### Windows (PowerShell)

```powershell
# 1. Crea i activa un entorn virtual
python -m venv .venv
.venv\Scripts\Activate.ps1

# 2. Instal·la les dependències
pip install -r requirements.txt
```

> Si en escriure `python` se t'obre la Microsoft Store, instal·la Python des de
> [python.org](https://www.python.org/downloads/) (marca «Add python.exe to PATH»),
> o desactiva l'àlies a *Configuració > Aplicacions > Àlies d'execució d'aplicacions*.
>
> Si `Activate.ps1` dóna un error de política d'execució, executa abans
> `Set-ExecutionPolicy -Scope Process -Bypass` (només afecta aquesta finestra),
> o bé activa l'entorn des de `cmd` amb `.venv\Scripts\activate.bat`.

### Linux / macOS

```bash
# 1. Crea i activa un entorn virtual
python3 -m venv .venv
source .venv/bin/activate

# 2. Instal·la les dependències
pip install -r requirements.txt
```

## Arrencada

Amb l'entorn virtual activat (a tots els sistemes operatius):

```bash
uvicorn backend.main:app --reload
```

Obre el navegador a **http://127.0.0.1:8000**

La base de dades `data/preguntes.db` es crea automàticament la primera vegada.
Aquest fitxer està al `.gitignore`: les preguntes no es pugen mai a GitHub.

## De l'eina d'autoria a producció (la web pública)

Aquesta app és **només d'autoria local**. Les preguntes viuen al fitxer
`data/preguntes.db`, que no es versiona ni s'ha de copiar tal qual a producció.
El pont cap a la web pública és **l'exportació**, no la base de dades:

1. Treballes les preguntes localment (crear, revisar, marcar-les com a revisades).
2. Quan en tens un lot a punt, vas a **Importa / Exporta** i fas clic a
   **«Exporta per a producció»**. Obtens un JSON net amb només les preguntes
   **revisades i actives** i amb els camps que necessita un test públic
   (`id`, `part`, `tema`, `any`, `enunciat`, `opcions` A–D, `correcta`,
   `explicacio`, `dificultat`, `referencia_legal`). No s'hi inclouen camps
   interns com `revisada`, `origen`, `font` ni les dates.
3. Aquest JSON és el que carregues a la web pública (sigui omplint la seva base
   de dades, sigui servint-lo directament). Pots filtrar abans per part, tema o
   origen si vols pujar només una porció.

Còpia de seguretat: si vols guardar o moure tot el banc (no només la versió de
producció), copia el fitxer `data/preguntes.db`, o fes una exportació JSON
completa des del mateix panell.

## Funcionalitats

- **Llista** amb filtres (part, tema, dificultat, revisada, activa), cerca de text
  lliure sobre enunciat i explicació, i paginació feta a SQL (aguanta milers de
  preguntes). La cel·la ✓/✗ de «revisada» es pot clicar per canviar l'estat sense
  obrir el formulari.
- **Formulari** de creació/edició amb id generat automàticament
  (`PC-T24-0001`, `PE-G-T23-0001`, `EX-2022-A1-0001`), selector de tema dependent
  de la part, botons «Desa», «Desa i crea següent» i «Elimina». Dreceres de
  teclat: `Ctrl+S` desa, `Ctrl+Retorn` desa i crea següent. En editar, pots
  **reassignar la part, el tema o l'any**; l'**id és immutable** (es genera un
  cop en crear la pregunta i no canvia mai), així que després d'una reassignació
  pot deixar de coincidir amb el tema actual — és informatiu, no una clau de
  classificació: els filtres i el progrés usen sempre el camp `tema`.
- **Validacions** en desar: opcions no buides, exactament una correcta, enunciat i
  explicació obligatoris, tema vàlid segons la part.
- **Detecció de duplicats en temps real** mentre escrius l'enunciat (normalització
  de text + similitud de difflib, llindar 0.85), i pantalla «Duplicats» que escaneja
  tota la base i llista parells sospitosos. L'escaneig complet usa un índex
  de tokens per descartar parells de manera barata; amb milers de preguntes pot
  trigar uns quants segons.
- **Panell de progrés** per part i tema, amb objectiu configurable per tema i barres
  de progrés.
- **Importació massiva** d'un JSON amb llista de preguntes (validades i passades pel
  detector de duplicats; informa de les rebutjades i per què).
- **Exportació** a JSON i a Excel (.xlsx), de tota la base o filtrada, i
  **exportació per a producció** (JSON net amb només les preguntes revisades i
  actives, sense camps interns d'autoria).

## Format d'importació JSON

Llista d'objectes sense `id` (es genera en importar):

```json
[
  {
    "part": "comuna",
    "tema": 24,
    "enunciat": "Text de la pregunta…",
    "opcio_a": "…",
    "opcio_b": "…",
    "opcio_c": "…",
    "opcio_d": "…",
    "correcta": "B",
    "explicacio": "Per què la B és correcta…",
    "dificultat": "normal",
    "font": "elaboració pròpia",
    "referencia_legal": "art. 19 LCSP",
    "revisada": false,
    "activa": true
  }
]
```

Per a exàmens reals: `"part": "examen_real"` i `"any": 2022` (sense `tema`).

Camp opcional `"origen"`: `"propi"` (per defecte) o `"academia"`, per distingir
les preguntes elaborades per tu de les recopilades de tests d'acadèmia.

## Importar els tests de l'acadèmia

Els JSON exportats de l'eina de tests de l'acadèmia (format amb `questions`,
`answers`, `topicId`…) es converteixen al format d'importació amb:

```bash
python scripts/converteix_tests_academia.py sortida.json entrada1.json entrada2.json
```

El fitxer `imports/academia_part_especifica.json` ja conté 80 preguntes de la
part específica (opció general) convertides i a punt per importar des de la
pantalla «Importa / Exporta».

## Títols dels temes

Els títols dels temes són a `backend/temes.py`. Són títols **orientatius**
(abreujats) basats en la Resolució PRE/2423/2022; edita aquest fitxer per
substituir-los pels títols literals del DOGC si ho prefereixes.

## Estructura del projecte

```
backend/        FastAPI: models, rutes, validacions, lògica de duplicats
frontend/       HTML + JS + CSS (servit pel mateix FastAPI)
data/           preguntes.db (ignorat per git)
```
