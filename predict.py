import requests, time
from datetime import datetime
from collections import Counter

# ============ 2 URL CỦA BẠN (đã điền sẵn) ============
BASE = "https://draw.ar-lottery01.com/K3/K3_1M"
URL_CURRENT  = f"{BASE}.json"
URL_HISTORY  = f"{BASE}/GetHistoryIssuePage.json"
# =====================================================

# ============ SỬA 2 DÒNG NÀY ============
TG_TOKEN = "9290368843:AAEbiXm18NAN6z-pWRZ2URdxnC0FcDvdSxQ"   # <-- TOKEN bot Telegram
TG_CHAT  = "7630150407"                      # <-- CHAT_ID của bạn
# ========================================

H = {"User-Agent": "Mozilla/5.0"}
STOP_AT = time.time() + 5*3600 + 50*60


def _get(url):
    sep = "&" if "?" in url else "?"
    r = requests.get(f"{url}{sep}ts={int(time.time()*1000)}", headers=H, timeout=10)
    r.raise_for_status()
    return r.json()


def get_current():
    return _get(URL_CURRENT)


def get_history():
    j = _get(URL_HISTORY)
    return j["data"]["list"]


def predict(hist):
    sums   = [it["sum"] for it in hist if isinstance(it.get("sum"), int)]
    digits = []
    for it in hist:
        p = it.get("premium", "")
        if len(p) == 3 and p.isdigit():
            digits.append([int(c) for c in p])

    sc   = Counter(sums[:100])
    hot  = [k for k, _ in sc.most_common(5)]
    cold = [k for k, _ in sc.most_common()[-5:]]

    pf = [Counter(), Counter(), Counter()]
    for d in digits[:120]:
        for i in range(3):
            pf[i][d[i]] += 1
    best = [c.most_common(3) for c in pf]

    markov = {}
    for i in range(len(sums) - 1):
        markov.setdefault(sums[i], Counter())[sums[i + 1]] += 1
    mp = markov.get(sums[0], Counter()).most_common(3) if sums else None

    combo = "".join(str(best[i][0][0]) for i in range(3))
    return hot, cold, best, mp, combo


def tg(text):
    try:
        requests.post(
            f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
            json={"chat_id": TG_CHAT, "text": text, "parse_mode": "HTML"},
            timeout=10,
        )
    except Exception as e:
        print("TG lỗi:", e)


def main():
    print(f"=== BAT DAU, dung luc {datetime.fromtimestamp(STOP_AT):%H:%M:%S} ===")
    last_sent = None

    while time.time() < STOP_AT:
        try:
            cur = get_current()
            nxt = cur.get("next", {})
            nxt_issue = nxt.get("issueNumber")
            nxt_start = nxt.get("startTime", 0) / 1000.0
            now = time.time()
            secs_left = nxt_start - now

            if nxt_issue and nxt_issue != last_sent and 5 <= secs_left <= 20:
                hist = get_history()
                if len(hist) >= 10:
                    hot, cold, best, mp, combo = predict(hist)
                    msg = (
                        f"🎯 <b>Du doan ky {nxt_issue}</b>\n"
                        f"⏰ Con {secs_left:.0f}s nua bat dau\n"
                        f"Combo: <b>{combo}</b> (tong {sum(int(c) for c in combo)})\n"
                        f"Tong hay ve: {hot}\n"
                        f"Tong lau ve: {cold}"
                    )
                    if mp:
                        msg += f"\nMarkov: {mp}"
                    for i, name in enumerate(["Tram", "Chuc", "D.vi"]):
                        msg += "\n" + name + " nong: " + str([f"{d}({c})" for d, c in best[i]])
                    tg(msg)
                    last_sent = nxt_issue
                    print(f"[{datetime.now():%H:%M:%S}] Da gui {nxt_issue} (truoc {secs_left:.0f}s)")
        except Exception as e:
            print("Loi:", e)

        time.sleep(3)

    print("=== HET GIO, workflow tu khoi dong lai ===")


if __name__ == "__main__":
    main()
