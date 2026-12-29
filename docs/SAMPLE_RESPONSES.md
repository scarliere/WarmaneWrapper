# Public response extracts

Anonymous GETs of the [Raiding example](https://armory.raiding.site/api/character/Puredecay/Icecrown) and related routes returned 200. These JSON projections omit identity, unrelated fields and additional rows. They preserve sampled keys and value types.

## Snapshot

```json
{
  "updatedAt": "2026-11-13T16:00:23+00:00",
  "items": [{"itemId":51286,"transmogId":null,"enchantId":3817,"gemId1":3628,"gemId2":3525,"gemId3":null}],
  "professions": [{"professionName":"Engineering","skill":427,"maxSkill":450}],
  "talents": {
    "spec1":{"name":"Survival","talentString":"000000000000000000000000000323051010000000000000000005000032500033330531135301331"},
    "spec2":{"name":"Marksman","talentString":"502000000000000000000000000353051010300132330251313515000032000000000000000000000"}
  },
  "uwuLogs":{"overallRank":81,"overallPoints":86.5066219579154,"specId":"3","specName":"Survival","updatedAt":"2026-11-13T16:00:34+00:00"}
}
```

Both strings contain 81 digits summing to 71 each. Preserve leading zeros. Neither length nor order is established for other classes. The UwU spec ID differs from the loadout number. The snapshot predates this review by weeks.

## Stats, achievements and gearsets

```json
{"stats":{"spec1":{"name":"Survival","loadout":1,"available":true,"level":80,"ratings":{"ranged_hit_rating":{"rating":164,"percent":5}}}}}
```

```json
{"available":true,"complete":true,"earnedCount":46,"cachedCategoryCount":8,"groups":[{"key":"icc_rs","title":"ICC + RS","raidSizes":[{"raidSize":10,"achievements":[{"id":4628,"raid":"Icecrown Citadel","section":"Lower Spire","difficulty":"heroic","earned":true,"earnedDate":"03/07/2020"}]}]}]}
```

```json
{"gearSets":[]}
```

Keep earnedDate as text until the date convention is known. Complete refers to supported category coverage.

## Reference dictionaries

One projected entry apiece from [gems](https://armory.raiding.site/api/gems), [glyphs](https://armory.raiding.site/api/glyphs) and [enchants](https://armory.raiding.site/api/enchants), in order.

```json
{"41386":{"item_id":41386,"name":"Spiked Titansteel Helm","enchant_id":2787,"effect_spell_id":null}}
```
```json
{"40896":{"item_id":40896,"glyph_id":161,"spell_id":54810,"item_spell_id":54854,"type":"major","class_id":11}}
```
```json
{"1":"Rockbiter 3"}
```

The gems dictionary includes a helmet. Treat dictionary membership as insufficient evidence that an item fits a socket.

## Archived Armory responses

[Blackrock talent HTML](https://github.com/scarliere/WarmaneAPI/blob/94332b3c1f1d25a9b414e02df08b869d65a1ae45/tests/fixtures/live/blackrock-talents.html) contains two spec containers, selected index 0 and 78 nodes per build. Holy, Protection and Retribution totals were 52/19/0 and 51/20/0. [Single-build HTML](https://github.com/scarliere/WarmaneAPI/blob/94332b3c1f1d25a9b414e02df08b869d65a1ae45/tests/fixtures/live/dojun-talents.html) contains 85 nodes totaling 58/0/13. All nine tree sums matched their headings.

[Match detail JSON](https://github.com/scarliere/WarmaneAPI/blob/94332b3c1f1d25a9b414e02df08b869d65a1ae45/tests/fixtures/live/blackrock-match-details.json) is an array. The first participant had string values for realm, charname, class, race, gender, teamname, teamnamerich, damageDone, deaths, healingDone, killingBlows, matchmaking_change and personal_change. Parse numeric text cautiously and strip markup before display.
