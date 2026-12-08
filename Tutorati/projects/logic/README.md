# 🧠✨ Logic Project: appunti personali 📝

Appunti sul progetto di Intro to AI 🤖 (planning, localization e mapping con la logica e Z3).

## 🎯 1. Cosa fa il progetto

Un agente 🟨 si muove su una griglia 15x6 con muri 🧱 e celle libere ⬜. Si muove di una cella alla volta (⬆️ UP, ⬇️ DOWN, ⬅️ LEFT, ➡️ RIGHT) e con `env.perceive()` vede le 4 celle intorno a sé 👀.

Devo risolvere tre task **con la logica**, usando il solver **Z3** ⚙️:

1. 🚀 **Planning**: conosco mappa, partenza (0,0) e goal (14,5). Trovo la sequenza di mosse **più corta**.
2. 📍 **Localization**: conosco solo la mappa. Capisco **dove** si trova l'agente.
3. 🗺️ **Mapping**: conosco solo partenza (1,1) e dimensioni. Ricostruisco la **mappa completa**.

💡 In tutti e tre descrivo il problema con variabili vero/falso e regole, e Z3 trova la risposta.

Valori di `perceive()` 👀:

| Valore | Significato |
| :---: | :--- |
| `-1` | 🚫 fuori dalla griglia |
| `0` | ⬜ cella libera |
| `1` | 🧱 muro |

Coordinate **(x, y)**: x = colonna, y = riga (cresce verso il basso ⬇️).

## ▶️ 2. Come farlo partire 🐍

Parto sempre da qui 📍 (terminale WSL, con il venv attivo):

```
(.venv_ia) kokino14@AlessioPC:/mnt/c/Users/kokin/Desktop/Prog_Script/Intro-To-IA$
```

Poi:

```bash
ls
cd Tutorati/projects
python -m logic.submission
```

| Cosa | Comando |
| :--- | :--- |
| ✅ Un task della consegna (si sceglie con `CURRENT_TASK` in cima al file) | `python -m logic.submission` |
| 🇮🇹 Lo stesso con la versione italiana | `python -m logic.submission_ita` |
| 👀 I tre ambienti del prof, senza soluzione | `python -m logic.environment` |

Se davanti al prompt non vedo `(.venv_ia)`, lo attivo prima di tutto 🔌:

```bash
source /mnt/c/Users/kokin/Desktop/Prog_Script/Intro-To-IA/.venv_ia/bin/activate
```

🔁 Tutti e tre i task di fila, senza toccare il file:

```bash
python -c "
import logic.submission as m
for task in [m.Task.PLANNING, m.Task.LOCALIZATION, m.Task.MAPPING]:
    m.CURRENT_TASK = task
    m.main()
"
```

⚙️ In cima al file: `CURRENT_TASK` sceglie il task, `RENDER_DELAY` la velocità dell'animazione 🐢.

## 📊 3. Come leggere il risultato 👀

| Task | Output sul terminale | Nella finestra |
| :--- | :--- | :--- |
| 🚀 Planning | `Solution: [...]` e `Goal reached!` | 🟨 va dal 🟩 (partenza) al 🟥 (goal) |
| 📍 Localization | `Estimated position: [(6, 1)]` | 🟨 = posizioni possibili: 6 → 2 → 1 |
| 🗺️ Mapping | `Starting MAPPING task...` | la griglia parte grigia ❓ e si scopre 🔦 |

| Scritta | Significato |
| :--- | :--- |
| `Solution` 📜 | lista delle mosse trovate |
| `Goal reached!` 🎉 | il piano eseguito nell'ambiente arriva davvero al goal |
| `Estimated position` 🎯 | l'unica posizione rimasta possibile |

## 🏆 4. Risultati

- 🚀 **Planning**: **33** mosse, il minimo possibile. Verificato anche con una BFS a parte 🔍
- 📍 **Localization**: trovata **(6, 1)** in 2 mosse (LEFT, UP) partendo da (7, 2). Provata da tutte le 38 celle libere: sempre giusta, al massimo 4 mosse ✅
- 🗺️ **Mapping**: mappa ricostruita **uguale a quella vera**, angoli compresi, in **54** passi 🎉

## 🧠 5. Come funziona il codice (`submission.py`)

Solver: **Z3**, usato come SAT solver ⚡

- 🔤 **Variabili**: `At(x, y, t)` = al tempo t sono in (x, y), `Move(a, t)` = al tempo t faccio l'azione a, `Wall(x, y)` = in (x, y) c'è un muro.
- ☝️ **"Esattamente uno"**: `Or` (almeno uno) + `AtMost` (al massimo uno).
- ❓ **Domande a Z3**: `solver.check(ipotesi)` dice se una cosa è **possibile** (`sat`) o **impossibile** (`unsat`), senza lasciare l'ipotesi nel solver.

### 🚀 Planning: SAT con orizzonte crescente

- 🟩 al tempo 0 sono **solo** nella partenza.
- ➡️ `add_step`: un'azione e una posizione a ogni tempo, e "se sono in p e faccio a, dopo sono nella cella vicina".
- 🚫 le `At` esistono solo per le celle libere, e le mosse verso muri o fuori griglia sono vietate.
- 🔁 provo 0, 1, 2, … passi: il primo orizzonte possibile è il **più corto**.
- 💡 il goal lo passo a `check()` come ipotesi, così riuso lo stesso solver.
- 📜 `extract_plan` legge le azioni vere dal modello.

### 📍 Localization: elimino le posizioni impossibili

- 🧱 do a Z3 tutti i muri della mappa nota e "parto da **una sola** cella libera".
- 👀 `add_observation`: "se sono qui, i vicini sono come li vedo".
- 🚧 `add_motion`: "se ero qui, ora sono là", oppure, se `env.act()` dà False, "davanti c'è un muro e sono fermo".
- ✅ `candidates`: le celle dove Z3 dice che è possibile essere.
- ✂️ `choose_actions` + `predict`: sulla mappa nota simulo cosa vedrebbe ogni candidato e scelgo la sequenza che li separa meglio, poi la eseguo **tutta**.
- 🎯 mi fermo quando resta un solo candidato.

### 🗺️ Mapping: deduco la mappa ed esploro

- ❓ parto con la mappa tutta a `-1`.
- 📝 `add_percept_facts`: la cella dove sono è libera e i vicini diventano `Wall` / `Not(Wall)`.
- 🔒 `add_enclosed_rule`: "una cella con tutti i vicini muri è irraggiungibile, quindi è un muro". Così deduco anche gli angoli, che non si vedono mai.
- 🤔 `update_map`: se "libera" è impossibile → muro `1` 🧱, se "muro" è impossibile → libera `0` ⬜.
- 🔦 `path_to_frontier`: BFS sulle celle libere note fino alla più vicina con vicini ignoti.
- 📸 a ogni passo salvo una copia della mappa nella storia.

### 🔒 Regole della consegna

- ✅ dall'ambiente uso solo `env.perceive()`, `env.act()` e le informazioni iniziali del template.
- ✅ non leggo mai `env.position`, `env.map`, `env.walls`.
- ✅ le definizioni di `solve_planning`, `solve_localization`, `solve_mapping` sono quelle del template.

## 🤔 6. Domande e risposte

**1. ⚙️ Perché ho usato Z3?**
Il progetto chiede di usare la logica. Con Z3 descrivo il problema con variabili vero/falso (`At`, `Move`, `Wall`) e regole, e il solver trova una soluzione che le rispetta tutte, oppure mi dice che è impossibile. Le stesse due domande ("è possibile?" / "è impossibile?") mi servono in tutti e tre i task.

**2. 🏆 Perché nel planning il piano trovato è il più corto?**
Provo gli orizzonti in ordine: 0, 1, 2, … passi. Per tutti quelli più piccoli Z3 risponde "impossibile", quindi il primo orizzonte possibile è la lunghezza minima (33 mosse).

**3. 💡 Perché passo il goal a `check()` e non con `add()`?**
Quello che aggiungo con `add()` resta nel solver per sempre. Se aggiungessi "al tempo T sono nel goal" e fallisse, al giro dopo dovrei essere nel goal sia a T sia a T+1. Passato a `check()` come ipotesi vale solo per quella domanda, così riuso lo stesso solver e aggiungo un passo alla volta.

**4. 🧱 Come impedisco di entrare nei muri?**
In due modi: le variabili `At` esistono solo per le celle libere, quindi non posso mai stare su un muro; e se la cella di arrivo è un muro o è fuori dalla griglia, vieto l'azione con `Not(And(At, Move))`.

**5. 📍 Come funziona la localization?**
La mappa è nota, quindi do al solver tutti i fatti `Wall`. Ogni percezione diventa "se sono qui, i vicini sono come li vedo", ogni mossa "se ero qui, ora sono là" (oppure "sono fermo e davanti c'è un muro", se `env.act()` restituisce False). Una cella è candidata se `At(x, y, t)` è ancora possibile. Mi fermo quando ne resta una.

**6. ☝️ Perché serve "una sola posizione" a ogni tempo nella localization?**
Le regole di movimento dicono solo dove vado partendo da una cella, ma non vietano di essere anche altrove. Senza `AtMost` il solver potrebbe rendere vera una `At(x, y, t)` che non deriva da nessuna partenza, e i candidati non diminuirebbero mai.

**7. ✂️ Come scelgo le mosse e perché eseguo tutta la sequenza?**
Sulla mappa nota simulo, per ogni candidato, cosa vedrebbe dopo una sequenza di mosse, e scelgo la sequenza più corta che lascia il gruppo di candidati indistinguibili più piccolo. Se eseguissi solo la prima mossa, al giro dopo potrei sceglierne un'altra e andare avanti e indietro all'infinito.

**8. 🎯 La localization trova la posizione iniziale o quella attuale?**
Quella attuale, che è quella che il template disegna e stampa: (6, 1). La partenza è (7, 2): da lì l'agente ha fatto LEFT e poi UP.

**9. 🗺️ Come funziona il mapping?**
Ogni percezione aggiunge fatti `Wall` / `Not(Wall)`, e la cella dove sono è libera. Per ogni cella ignota chiedo a Z3 se "libera" è impossibile (allora è un muro) o se "muro" è impossibile (allora è libera). Per esplorare uso una BFS sulle celle già sapute libere verso la più vicina che ha ancora vicini ignoti. La posizione la calcolo io, da `starting_position` e dal risultato di `env.act()`.

**10. 🔒 Perché ho aggiunto la regola delle celle chiuse nel mapping?**
Nella mappa ci sono 11 celle (gli angoli e alcuni muri di bordo) che non si vedono mai da nessuna cella raggiungibile, quindi senza una regola in più resterebbero ignote. Con "una cella con tutti i vicini muri è un muro" le deduco: è irraggiungibile, quindi per l'agente equivale a un muro. Così la mappa finale coincide con quella vera.

**11. ✅ Perché non violo le regole del prof?**
Non leggo mai `env.position`, `env.map`, `env.walls` o altri attributi interni. Uso solo `env.perceive()`, `env.act()` e le informazioni iniziali passate dal template. `predict` usa la mappa nota della localization, che il template mi dà, e non muove l'agente.

## 📁 7. File del progetto

| File | Cosa è |
| :--- | :--- |
| `logic/submission.py` | 📤 la consegna (inglese, Z3) |
| `logic/submission_ita.py` | 🇮🇹 stessa soluzione, commenti in italiano e spiegazione delle scelte, per studiare |
| `logic/example.py` | 📋 template del prof |
| `logic/environment.py` | 🌍 l'ambiente (non toccare) |
| `logic/__init__.py` | 📦 file vuoto che rende `logic` un pacchetto |
| `README_mio.md` | 📝 questi appunti |