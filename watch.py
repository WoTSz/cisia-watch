import os, json, sys, requests
from bs4 import BeautifulSoup

URL = "https://testcisia.it/calendario.php?tolc=cents&l=gb&lingua=inglese"
STATE_FILE = "state.json"
CLOSED = "NOT LONGER AVAILABLE"


def fetch_rows():
    r = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    rows = {}
    for tr in soup.select("table tr"):
        td = [c.get_text(" ", strip=True) for c in tr.find_all("td")]
        if len(td) >= 8:
            key = f"{td[0]}|{td[1]}|{td[3]}|{td[7]}"
            rows[key] = {"state": td[6], "seats": td[5], "deadline": td[4]}
    return rows


def notify(title, msg):
    requests.post(
        f"https://ntfy.sh/{os.environ['NTFY_TOPIC']}",
        data=msg.encode("utf-8"),
        headers={"Title": title, "Priority": "high", "Click": URL},
        timeout=30,
    )


new = fetch_rows()
if not new:
    sys.exit("Tablo okunamadi, sayfa yapisi degismis olabilir")

try:
    old = json.load(open(STATE_FILE)) if os.path.exists(STATE_FILE) else None
except Exception:
    old = None

if old is not None:
    alerts = []
    for k, v in new.items():
        if k not in old:
            alerts.append(f"YENI: {k} -> {v['state']} (son basvuru {v['deadline']})")
        elif v["state"] != old[k]["state"] and v["state"] != CLOSED:
            alerts.append(f"ACILDI: {k} -> {v['state']} ({v['seats']} kontenjan)")
    if alerts:
        notify("CISIA CEnT-S: basvuru hareketi", "\n".join(alerts[:10]))

with open(STATE_FILE, "w") as f:
    json.dump(new, f, indent=1, ensure_ascii=False)
