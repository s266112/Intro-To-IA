# 🔴🟡✨ Connect 4 (Forza 4): appunti personali 📝

Appunti sul progetto di Intro to AI 🤖 (giochi a due giocatori con Minimax e potatura alfa-beta).

## 🎯 1. Cosa fa il progetto

Un agente 🤖 gioca da solo a **Forza 4** su una griglia di 6 righe × 7 colonne. A ogni turno il gioco chiama `act(game)` e l'agente risponde con **una colonna da 0 a 6**.

| Giocatore | Disco | Sulla griglia | Turno |
| :--- | :---: | :---: | :---: |
| A | 🔴 rosso | `1` | primo |
| B | 🟡 giallo | `2` | secondo |

- ⬇️ il disco cade nella cella libera più in basso della colonna
- 🏆 vince chi mette **4 dischi in fila** (orizzontale, verticale o diagonale)
- 🤝 griglia piena senza vincitore = pareggio

💡 L'agente deve giocare bene sia da **primo** che da **secondo**, e può simulare le mosse solo su una **copia** della griglia.

## ▶️ 2. Come farlo partire 🐍

Parto sempre da qui 📍 (terminale WSL, con il venv attivo):

```
(.venv_ia) kokino14@AlessioPC:/mnt/c/Users/kokin/Desktop/Prog_Script/Intro-To-IA$
```

Poi:

```bash
ls
cd Tutorati/projects
python -m connect4.test
```

| Cosa | Comando |
| :--- | :--- |
| 🤖 Agente contro sé stesso (usa `connect4/submission.py`) | `python -m connect4.test` |
| 🎮 Io contro l'agente (chi inizia è casuale, si clicca sulla colonna) | `python -m connect4.test --pve True` |
| 🧪 Prova pezzo 1: funzioni sulla griglia | `python -m connect4.prova_pezzo1` |
| 🧪 Prova pezzo 2: valutazione | `python -m connect4.prova_pezzo2` |
| 🧪 Prova pezzo 3: Minimax (vince, blocca, batte il casuale) | `python -m connect4.prova_pezzo3` |
| 🧪 Prova pezzo 4: alfa-beta (confronto con Minimax puro) | `python -m connect4.prova_pezzo4` |
| 🧪 Prova pezzo 5: scelta di `DEPTH` (circa 1 minuto e mezzo) | `python -m connect4.prova_pezzo5` |

Se davanti al prompt non vedo `(.venv_ia)`, lo attivo prima di tutto 🔌:

```bash
source /mnt/c/Users/kokin/Desktop/Prog_Script/Intro-To-IA/.venv_ia/bin/activate
```

## 📊 3. Come leggere il risultato 👀

`connect4.test` non stampa niente: il risultato si vede nella **barra in alto della finestra** 🪟

| Scritta | Significato |
| :--- | :--- |
| `PLAYER A WINS!` 🔴 | ha vinto A (chi ha iniziato) |
| `PLAYER B WINS!` 🟡 | ha vinto B |
| `IT'S A DRAW!` 🤝 | pareggio |

I 4 dischi vincenti sono cerchiati di bianco ⚪ e dopo 4 secondi la finestra si chiude da sola.

Le prove `prova_pezzoN` stampano ogni risultato con accanto `(atteso …)`: se ogni valore è uguale al suo atteso, quel pezzo funziona ✅

## 🏆 4. Risultati

- 🎲 contro un giocatore casuale: **10 vinte su 10 da primo** e **10 vinte su 10 da secondo**
- 🎯 vince subito quando può e blocca l'avversario quando sta per fare 4
- ✂️ alfa-beta sceglie **sempre la stessa mossa** di Minimax puro (30 su 30), ma è **circa 10 volte più veloce** (0,012 s contro 0,115 s)
- ⚡ con `DEPTH = 6`: **0,07 s in media** per mossa, mossa più lenta 0,44 s

## 🧠 5. Come funziona il codice (`submission.py`)

Algoritmo: **Minimax con potatura alfa-beta**, profondità 6 🌳✂️

- 🔺 **MAX** = il mio turno: cerco il valore più alto
- 🔻 **MIN** = il turno dell'avversario: cerca il valore più basso per me

### 🧱 Funzioni sulla griglia

- 🔢 **`whose_turn`**: conta i dischi. Pari → tocca ad A (`1`), dispari → tocca a B (`2`).
- 📋 **`legal_moves`**: colonne con la cella in alto (riga 0) vuota.
- ⬇️ **`drop` / `undo`**: mettono e tolgono un disco sulla mia copia della griglia, invece di copiarla a ogni prova.
- 🔍 **`is_win`**: controlla le 4 direzioni solo attorno all'ultimo disco messo.

### 📏 Valutazione (`evaluate`)

Quando Minimax arriva a profondità 0, do un voto alla posizione guardando le **69 finestre** di 4 celle in fila (calcolate una volta sola all'avvio):

| Dentro la finestra | Punti |
| :--- | :---: |
| 3 dischi miei, il resto vuoto | +5 |
| 2 dischi miei, il resto vuoto | +2 |
| 3 dell'avversario, il resto vuoto | −5 |
| 2 dell'avversario, il resto vuoto | −2 |
| dischi di tutti e due ("finestra morta") | 0 |

⭐ In più: +3 per ogni mio disco nella colonna centrale, −3 per ogni disco dell'avversario.

### 🌳 Minimax (`minimax`)

1. 📋 leggo le colonne giocabili, dal centro verso i bordi
2. 🤝 griglia piena → pareggio, valore 0
3. 📏 profondità 0 → uso `evaluate`
4. 🔺🔻 decido se sono MAX (muovo io) o MIN (muove l'avversario)
5. 🔁 provo ogni colonna con `drop`
6. 🏆 se chi ha mosso vince → `WIN_SCORE + depth` (meglio vincere presto); altrimenti chiamo `minimax` per l'altro giocatore con una mossa in meno, poi `undo`
7. 🔄 aggiorno il valore migliore e alpha (MAX) o beta (MIN)
8. ✂️ se `alpha >= beta` → potatura, salto le colonne rimaste

### ✂️ Potatura alfa-beta

- 🔺 **alpha** = il minimo che io mi sono già garantito
- 🔻 **beta** = il massimo che l'avversario mi lascerebbe
- se `alpha >= beta` la posizione non verrà mai raggiunta giocando bene, quindi non serve esplorarla
- 🎯 `MOVE_ORDER = [3, 2, 4, 1, 5, 0, 6]`: provando prima le colonne centrali trovo subito un alpha alto e poto di più

### 🤖 `act(game)`

1. 📸 prendo una copia della griglia con `game.get_observations()` e capisco chi sono con `whose_turn`
2. 🏁 inizializzo la mossa migliore
3. 🔁 provo ogni colonna dal centro verso i bordi
4. 🏆 se vinco subito, gioco quella colonna
5. 🌳 altrimenti chiedo a `minimax` quanto vale (con alpha = migliore valore trovato finora)
6. ✅ tengo la colonna con il valore più alto (a parità, la più centrale)

### 📐 Perché `DEPTH = 6`

| `DEPTH` | Media per mossa | Mossa più lenta |
| :---: | :---: | :---: |
| 4 | 0,011 s | 0,10 s |
| 5 | 0,036 s | 0,20 s |
| 6 ✅ | 0,070 s | 0,44 s |
| 7 | 0,227 s | 1,87 s |

Ogni livello in più moltiplica il tempo. La 6 resta veloce, e nelle sfide la 7 non risultava chiaramente più forte.

## 📁 6. File del progetto

| File | Cosa è |
| :--- | :--- |
| `connect4/submission.py` | 📤 la consegna (inglese, Minimax con alfa-beta) |
| `connect4/submission_ita.py` | 🇮🇹 stessa soluzione, commenti in italiano e spiegazione delle scelte, per studiare |
| `connect4/prova_pezzo1.py` … `prova_pezzo5.py` | 🧪 le mie prove, un pezzo alla volta |
| `connect4/example.py` | 📋 template del prof |
| `connect4/game.py` | 🌍 il gioco (non toccare) |
| `connect4/test.py` | 🧪 test del prof (non toccare) |
| `connect4/runner.py` | 🎮 loop di gioco del prof (non toccare) |