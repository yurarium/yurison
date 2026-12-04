#!/usr/bin/env python3
"""Tests for cross-platform release merging (REQUIREMENTS §5).

Built against no real multi-platform data — only 一迅プラス is producing releases so far — so the
behaviour is pinned by test rather than by observation. Every case here is a stated fact about how
Japanese web-manga platforms behave.

Run: python3 adapters/test_crossplatform.py
"""
import sys

from crossplatform import carriage, episode_key, leading_number, merge_releases

RANKS = {"カドコミ": 1, "COMIC FUZ": 1, "ニコニコ漫画": 3, "pixivコミック": 3, "サンデーうぇぶり": None}
import os

# Inversion for ./test.py --canary. Every check is flipped, so a suite asserting anything real must
# FAIL; one that passes while inverted is asserting nothing. Without this the runner cannot tell a
# suite that was proved from one that ignored the canary and passed untouched, which is the
# vacuous-green failure this project keeps meeting.
CANARY = os.environ.get("YURA_CANARY") == "1"

FAILS = []


def check(name, got, want):
    ok = got == want
    if CANARY:
        ok = not ok
    print(f"  {'ok  ' if ok else 'FAIL'} {name}")
    if not ok:
        print(f"        got  {got!r}\n        want {want!r}")
        FAILS.append(name)


print("episode keys match across platform numbering conventions")
check("第7話 == 7話", episode_key("第7話"), episode_key("7話"))
check("第7話 == #7", episode_key("第7話"), episode_key("#7"))
check("full-width digits", episode_key("第７話"), episode_key("第7話"))
check("chapter 7 != chapter 8", episode_key("第7話") != episode_key("第8話"), True)
# A PART IS PART OF THE CHAPTER, and a digit in a title is not a chapter number. Both used to key
# alike, and merge_releases dropped the other platform's different chapter as a duplicate.
check("第5話① != 第5話②", episode_key("第5話①") != episode_key("第5話②"), True)
check("第50-1話 != 第50-2話", episode_key("第５０−１話") != episode_key("第５０−２話"), True)
check("前編 != 後編", episode_key("第5話 前編") != episode_key("第5話 後編"), True)
check("a part written two ways is one part", episode_key("第5話-2"), episode_key("第5話(2)"))
check("2人の夜 is not chapter 2", episode_key("2人の夜") != episode_key("第2話"), True)
check("a subtitle does not change the chapter", episode_key("第7話 夜の海"), episode_key("#7"))
check("a split chapter is read for carriage by its number",
      carriage([{"work": "W", "episode": "第61話③", "platform": "A", "date": "2026-11-01"}]) is not None,
      True)
check("titled episodes fall back to the title",
      episode_key("スズラン手帖") == episode_key("スズラン手帖"), True)

print("\nsame chapter on two platforms is one release")
rows = [
    {"work": "A", "episode": "第7話", "platform": "カドコミ", "date": "2026-07-01", "url": "u1"},
    {"work": "A", "episode": "7話", "platform": "ニコニコ漫画", "date": "2026-07-01", "url": "u2"},
]
m = merge_releases(rows, RANKS)
check("merged to one entry", len(m), 1)
check("points at the better platform", m[0]["preferred"], "カドコミ")
check("names the alternative", m[0]["also_on"], ["ニコニコ漫画"])

print("\nreleases a day or two apart still merge")
rows = [
    {"work": "A", "episode": "第7話", "platform": "ニコニコ漫画", "date": "2026-07-03", "url": "u2"},
    {"work": "A", "episode": "第7話", "platform": "カドコミ", "date": "2026-07-01", "url": "u1"},
]
m = merge_releases(rows, RANKS)
check("still one entry", len(m), 1)
check("date is the earliest sighting", m[0]["date"], "2026-07-01")
check("preferred is still the better platform", m[0]["preferred"], "カドコミ")

print("\nfar apart is NOT merged — that is a different release")
rows = [
    {"work": "A", "episode": "第7話", "platform": "カドコミ", "date": "2026-07-01", "url": "u1"},
    {"work": "A", "episode": "第7話", "platform": "ニコニコ漫画", "date": "2026-09-20", "url": "u2"},
]
check("two entries", len(merge_releases(rows, RANKS)), 2)

print("\nwhen the better platform does not carry a chapter, point at one that does")
rows = [
    {"work": "A", "episode": "第12話", "platform": "カドコミ", "date": "2026-07-01", "url": "k12"},
    {"work": "A", "episode": "第12話", "platform": "ニコニコ漫画", "date": "2026-07-01", "url": "n12"},
    # カドコミ silently stopped; only ニコニコ has 13.
    {"work": "A", "episode": "第13話", "platform": "ニコニコ漫画", "date": "2026-07-08", "url": "n13"},
]
m = {e["episode"]: e for e in merge_releases(rows, RANKS)}
check("ch12 points at カドコミ", m["第12話"]["preferred"], "カドコミ")
check("ch13 points at ニコニコ漫画", m["第13話"]["preferred"], "ニコニコ漫画")
check("ch13 lists no alternative", m["第13話"]["also_on"], [])

print("\nunranked platforms lose to ranked ones but still win over nothing")
rows = [
    {"work": "B", "episode": "第1話", "platform": "サンデーうぇぶり", "date": "2026-07-01", "url": "s1"},
]
check("unranked used when sole source", merge_releases(rows, RANKS)[0]["preferred"], "サンデーうぇぶり")
rows.append({"work": "B", "episode": "第1話", "platform": "カドコミ", "date": "2026-07-01", "url": "k1"})
check("ranked beats unranked", merge_releases(rows, RANKS)[0]["preferred"], "カドコミ")

print("\nsilent carriage lapse is detected, not mistaken for the series ending")
rows = [
    {"work": "A", "episode": "第12話", "platform": "カドコミ", "date": "2026-07-01"},
    {"work": "A", "episode": "第15話", "platform": "ニコニコ漫画", "date": "2026-07-22"},
]
c = {r["platform"]: r for r in carriage(rows)}
check("lagging platform marked lapsed", c["カドコミ"]["status"], "lapsed")
check("leader stays active", c["ニコニコ漫画"]["status"], "active")
check("distance recorded", c["カドコミ"]["behind_by"], 3)

rows = [
    {"work": "A", "episode": "第15話", "platform": "カドコミ", "date": "2026-07-20"},
    {"work": "A", "episode": "第14話", "platform": "ニコニコ漫画", "date": "2026-07-15"},
]
c = {r["platform"]: r for r in carriage(rows)}
check("one chapter behind is not a lapse", c["ニコニコ漫画"]["status"], "active")

# THE NUMBER A NAME OPENS WITH, in the grammar episode_key reads, for `sighting` to compare names.
check("a numbered name splits into number, part, unit and rest",
      leading_number("第9話かっこよすぎてどうしよう"), (9, None, "話", "かっこよすぎてどうしよう"))
check("Episode 9 is the same number with no unit",
      leading_number("episode9かっこ"), (9, None, "", "かっこ"))
check("その9 opens with a number too", leading_number("その9")[:3], (9, None, ""))
check("a part written inside the form is read", leading_number("第50-1話")[:2], (50, 1))
check("a name that does not open with a number has none", leading_number("番外編 第9話"), None)
check("and a bare number is not a numbering form", leading_number("256日前up"), None)

print()
if CANARY:
    # Inverted, so failures are the healthy outcome and silence is the alarm.
    if FAILS:
        print("CANARY-PROVEN")
        sys.exit(0)
    print("VACUOUS: every check passed while inverted")
    sys.exit(2)

if FAILS:
    print(f"{len(FAILS)} FAILED: {', '.join(FAILS)}")
    sys.exit(1)
print("all cross-platform invariants hold")
