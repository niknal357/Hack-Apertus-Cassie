#!/usr/bin/env python3
"""Fetch SRF show pages and RSS XML only; never fetch audio enclosures."""
from __future__ import annotations
import csv, json, re, sys, time
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "rss"
RAW.mkdir(parents=True, exist_ok=True)
SHOWS = {
    "dini-mundart": "Dini Mundart",
    "dini-mundart-schnabelweid": "Dini Mundart - Schnabelweid",
    "zytlupe": "Zytlupe",
    "zivadiliring": "Zivadiliring",
    "persoenlich": "Persönlich",
    "input": "Input",
    "focus": "Focus",
    "espresso": "Espresso",
    "wissenschaftsmagazin": "Wissenschaftsmagazin",
    "hoerspiel": "Hörspiel",
    "regional-diagonal": "Regional Diagonal",
    "ratgeber": "Ratgeber",
    "sinerzyt": "Sinerzyt",
    "schwiiz-und-duetlich": "Schwiiz und dütlich",
    "srf-musikwelle-brunch": "SRF Musikwelle Brunch",
    "sounds": "Sounds!",
    "sounds-zentrale": "Sounds! Zentrale",
    "puls": "Puls",
}

def fetch(url: str) -> bytes:
    req = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; catalogue-research/1.0)"})
    with urlopen(req, timeout=40) as r:
        return r.read()

def parse_duration(value: str | None) -> int | None:
    if not value:
        return None
    s = value.strip()
    try:
        if re.fullmatch(r"\d+", s):
            return int(s)
        bits = [int(x) for x in s.split(":")]
        if len(bits) == 2:
            return bits[0]*60 + bits[1]
        if len(bits) == 3:
            return bits[0]*3600 + bits[1]*60 + bits[2]
    except ValueError:
        pass
    return None

def local_text(item, names):
    for node in item.iter():
        if node.tag.split('}')[-1] in names and node.text:
            return node.text.strip()
    return None

rows=[]
for slug,title in SHOWS.items():
    page = f"https://www.srf.ch/audio/{slug}"
    row={"slug":slug,"title":title,"page_url":page,"status":""}
    try:
        html=fetch(page).decode("utf-8","replace")
    except Exception as e:
        row["status"]="PAGE_ERROR: "+str(e)
        rows.append(row); continue
    candidates = re.findall(r'data-clipboard-data="(https://www\.srf\.ch/feed/podcast/[^\"]+)', html)
    if not candidates:
        candidates = re.findall(r'href="podcast://(www\.srf\.ch/feed/podcast/[^\"]+)',html)
        candidates = ["https://"+x for x in candidates]
    feed = candidates[0] if candidates else None
    if not feed:
        row["status"]="NO_FEED_LINK"
        rows.append(row); continue
    row["feed_url"]=feed
    try:
        xml=fetch(feed)
        feedfile=RAW/(slug+".xml")
        feedfile.write_bytes(xml)
        root=ET.fromstring(xml)
        channel=next((n for n in root.iter() if n.tag.split('}')[-1]=='channel'),root)
        items=[n for n in channel if n.tag.split('}')[-1]=='item']
        seconds=[]; dates=[]
        transcript_items=0; described_items=0; subtitle_items=0
        for item in items:
            dur=parse_duration(local_text(item,{"duration"}))
            if dur is not None: seconds.append(dur)
            pub=local_text(item,{"pubDate"})
            if pub:
                try:
                    dates.append(parsedate_to_datetime(pub))
                except (TypeError, ValueError):
                    pass
            names={n.tag.split('}')[-1].lower() for n in item.iter()}
            if "transcript" in names: transcript_items += 1
            if "description" in names or "summary" in names: described_items += 1
            if "subtitle" in names: subtitle_items += 1
        row.update({
            "status":"OK", "rss_file":feedfile.name,
            "episode_count":len(items),"duration_count":len(seconds),
            "sum_seconds":sum(seconds),"mean_seconds":round(sum(seconds)/len(seconds),1) if seconds else None,
            "median_seconds":sorted(seconds)[len(seconds)//2] if seconds else None,
            "min_pubdate":min(dates).date().isoformat() if dates else None,
            "max_pubdate":max(dates).date().isoformat() if dates else None,
            "durations_missing":len(items)-len(seconds),
            "items_with_transcript_tag":transcript_items,
            "items_with_summary_or_description":described_items,
            "items_with_subtitle_tag":subtitle_items,
        })
    except Exception as e:
        row["status"]="FEED_ERROR: "+str(e)
    rows.append(row)
    time.sleep(.2)

(ROOT/"feed_metadata.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
with (ROOT/"feed_metadata.csv").open("w",newline="",encoding="utf-8") as f:
    keys=list(dict.fromkeys(k for r in rows for k in r))
    w=csv.DictWriter(f,fieldnames=keys); w.writeheader(); w.writerows(rows)
for r in rows:
    print(json.dumps(r,ensure_ascii=False))
