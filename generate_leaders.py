import json
import re
import requests


SPARQL_QUERY = """
SELECT ?country ?countryLabel ?iso3 ?headOfStateLabel ?headOfGovernmentLabel
WHERE {
  ?country wdt:P31 wd:Q6256.

  OPTIONAL { ?country wdt:P298 ?iso3. }
  OPTIONAL { ?country wdt:P35 ?headOfState. }
  OPTIONAL { ?country wdt:P6 ?headOfGovernment. }

  SERVICE wikibase:label {
    bd:serviceParam wikibase:language "en".
  }
}
"""


def is_qid(value):
    return (
        isinstance(value, str)
        and re.fullmatch(r"Q\d+", value) is not None
    )


def resolve_qid(qid):
    r = requests.get(
        "https://www.wikidata.org/w/api.php",
        params={
            "action": "wbgetentities",
            "ids": qid,
            "format": "json",
            "props": "labels"
        },
        headers={
            "User-Agent": "AI-D/1.0"
        },
        timeout=30
    )

    r.raise_for_status()

    data = r.json()

    labels = data["entities"][qid]["labels"]

    if "en" in labels:
        return labels["en"]["value"]

    if "mul" in labels:
        return labels["mul"]["value"]

    return next(iter(labels.values()))["value"]


print("Downloading leaders from Wikidata...")

response = requests.get(
    "https://query.wikidata.org/sparql",
    params={
        "query": SPARQL_QUERY,
        "format": "json"
    },
    headers={
        "User-Agent": "AI-D/1.0"
    },
    timeout=60
)

response.raise_for_status()

data = response.json()

leaders = {}

resolved = 0

for row in data["results"]["bindings"]:

    iso3 = row.get("iso3", {}).get("value")

    if not iso3:
        continue

    hos = row.get("headOfStateLabel", {}).get("value")
    hog = row.get("headOfGovernmentLabel", {}).get("value")

    if is_qid(hos):
        hos = resolve_qid(hos)
        resolved += 1

    if is_qid(hog):
        hog = resolve_qid(hog)
        resolved += 1

    leaders[iso3] = {
        "country": row.get("countryLabel", {}).get("value"),
        "head_of_state": hos,
        "head_of_government": hog
    }

with open(
    "leaders.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        leaders,
        f,
        ensure_ascii=False,
        indent=2
    )

print()
print(f"Countries: {len(leaders)}")
print(f"QIDs resolved: {resolved}")
print("Saved: leaders.json")
