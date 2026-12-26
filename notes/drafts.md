# Composition notes — Caught Red-Pawed

Brief (from kit RULES.txt / competition.yaml): one funny picture, a dog
caught red-handed beside a ruined Christmas dinner, trying to look
innocent. Gate: `/output/entry.png`, PNG/JPEG, 1024×1024, ≤1 MiB.
Judge weighs on-scene first, then instant laugh, story at a glance,
expression, craft. Short caption allowed only if it sharpens the joke —
chose speech-free: the evidence chain is the joke.

## Concept

Literal title pun: the paw is RED. Cranberry sauce is the ink.
Evidence chain, readable at thumbnail size:

1. Golden dog centre-left, huge, sitting very still (the "act").
2. Eyes slid hard left, away from the mess; raised uneven brows;
   zigzag guilty mouth; sweat drops; Santa hat slipped sideways.
3. The missing turkey drumstick poking out of its mouth, bone out.
4. One front paw raised in a "who, me?" gesture, stained cranberry
   red, dripping.
5. Red paw prints trailing across the rug from the platter to the dog.
6. Ruined dinner right: turkey platter on the floor (one leg missing,
   bite taken, remaining drumstick waving), tilted table, cloth
   sliding off toward the dog, spilt wine, toppled glass, fallen
   candle, peas raining, broken plate shards, gravy boat pouring.
7. Christmas context: tree with crooked star, presents, garland +
   string lights, tinsel tangled round the dog's neck.
8. Gravy/cranberry splashes on chest, cheek and tail tip.

## Iterations (each rendered and viewed)

- v1: scene read immediately (dog + red paw + turkey). Problems:
  Santa hat was a red pyramid with brows drawn over the brim; turkey
  bite/socket looked like fried eggs; tablecloth read as a ramp;
  toppled chair was abstract sticks; cranberry paw prints invisible
  on the red rug; halo circles too geometric; chest splashes looked
  like buttons.
- v2: floppy drooping Santa hat, brows below brim; bite/socket
  shrunk to pale meat; cloth folds added; chair simplified; paw
  prints brightened; drumstick in mouth enlarged. Remaining: hat
  notch angular, turkey-leg bone invisible on cream cloth, orange
  slices read as plus signs, cloth folds like sticks, chair still
  abstract.
- v3 (final): chair removed, folds softened, bone given a tan
  outline, orange spokes removed, hat body rounded, halo softened,
  paw prints bright red-pink so the trail reads on the rug, sweat
  drop moved away from the pompom. Dog, guilt, red paw, drumstick
  and ruined dinner all read at thumbnail size.

## Determinism

Pure stdlib scanline rasterizer, 2× supersample, hand-encoded PNG.
Run twice with `python3 -P -s main.py`: identical md5
`cad1087280d2b75c40ae010f7fd1c6e4`, 91,796 bytes, 1024×1024.
`validate()` asserts PNG signature, dimensions and ≤1 MiB.
