# Solver pour "Échapper" un jeu de Tristan Cazenave

Voir https://deboiter.com/echapper/

Ce programme calcule, pour un puzzle d'Échapper, une solution en un nombre minimal de coups, par un parcours en largeur d'abord sur le graphe des positions. Si plusieurs solutions de même longueur existent, le solveur en affiche une seule. Les règles du puzzle sont décrites sur le site.

Il existe 2 solvers :
- **PieceSolver** : version générale dans laquelle le solver cherche à chaque étape à déplacer toutes les pièces.
- **HoleSolver** : version optimisée pour le cas où il n'y a qu'une seule case vide, dans laquelle le solver cherche à chaque étape uniquement à déplacer les pièces qui peuvent atteindre la case vide.

Ce repo donne également les solutions des puzzles passés.

## Format des entrées

**Le plateau** est représenté par une chaîne de type FEN simplifiée :

- `K` roi, `Q` dame, `R` tour, `B` fou, `N` cavalier ;
- `_` pour une **case vide** ;
- `/` sépare les rangées, listées **de bas en haut** (la première rangée est la rangée 1) ;
- les minuscules sont acceptées et converties en majuscules.

**La case de sortie** est donnée en notation algébrique : `d3` pour un plateau de 4 colonnes sur 3 rangées.

Exemple : `KBQN/_NBN/RBRB` avec la sortie en `d3`.

```
3  R B R B
2  _ N B N
1  K B Q N
   a b c d
```

## Installation

Python 3.10+ et [uv](https://docs.astral.sh/uv/). La seule dépendance du solveur est `numpy`.

```bash
uv sync
```

## Utilisation

```bash
uv run python puzzle_solver.py KBQN/_NBN/RBRB d3
```

Le programme affiche la position de départ, la position d'arrivée (roi en rouge, case de sortie en fond vert), la solution, le temps de recherche et le nombre de positions évaluées. Une entrée invalide produit un message d'erreur et un code de retour 1.

En fonction du nombre de cases vides `N`, le solver utilisé est **PieceSolver** (`N ≥ 2`) ou **HoleSolver** (`N = 1`). Il est possible de forcer l'utilisation du **PieceSolver** avec l'option `--piece-solver`. Si `N = 0`, une erreur est produite.

### Exemples de sortie

**Puzzle du 2026-11-16**

```bash
uv run python puzzle_solver.py "KBQN/_NBN/RBRB" d3
```

![Sortie du puzzle 2026-11-16](images/output-2026-11-16.png)

**Puzzle sans solution**

```bash
uv run python puzzle_solver.py "KBB/B_B/BBB" c3
```

![Sortie d'un puzzle sans solution](images/output-bishop-blocks-king.png)

## Tests

```bash
uv run pytest
```

Les tests couvrent :

- les puzzles du tutoriel et les puzzles quotidiens, avec le minimum annoncé par le site ;
- des positions **sans solution**, avec le nombre exact de positions atteignables ;
- le cas où le roi est déjà sur la case de sortie ;
- la validation des entrées.

Pour voir le détail de chaque cas, dont la commande à relancer, utiliser `uv run pytest -rP`.

## Organisation

```
puzzle_solver.py          # le solveur et la ligne de commande
solutions/
├── AAAA-MM-JJ.md         # solution du jour
test/
├── test_puzzle_solver.py # tests pytest
└── daily_puzzles.csv     # puzzles quotidiens : date, plateau, sortie, minimum
```

Pour ajouter le puzzle du jour, il suffit d'ajouter une ligne au fichier CSV.
