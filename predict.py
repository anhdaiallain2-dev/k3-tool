import requests, time
from datetime import datetime
from collections import Counter

# ============ CẤU HÌNH ============
BASE = "https://draw.ar-lottery01.com/K3/K3_1M"
URL_CURRENT  = f"{BASE}.json"
URL_HISTORY  = f"{BASE}/GetHistoryIssuePage.json"

# BẠN NHỚ ĐIỀN LẠI TOKEN VÀ CHAT ID CỦA BẠN VÀO ĐÂY NHÉ (Nếu đã thu hồi token cũ)
TG_TOKEN = "9290368843:AAEbiXm18NAN6z-pWRZ2URdxnC0FcDvdSxQ" 
TG_CHAT  = "7630150407" 

H = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
    "Origin": "https://82vn.com",
    "Referer": "https://82vn.com/"
}

# TỰ ĐỘNG DỪNG SAU 1 TIẾNG (3600 giây)
STOP_AT = time.time() + 3600 
# ==================================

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
    sums = [it["sum"] for it in hist if isinstance(it.get("sum"), int)]
    digits = []
    for it in hist:
        p = it.get("premium", "")
        if len(p) == 3 and p.isdigit():
            digits.append([int(c) for c in p])

    # Tính toán cầu
    sc = Counter(sums[:100])
    hot = [k for k, _ in sc.most_common(3)] # Chỉ lấy top 3
    cold = [k for k, _ in sc.most_common()[-3:]]

    pf = [Counter(), Counter(), Counter()]
    for d in digits[:100]:
        for i in range(3):
            pf[i][d[i]] += 1
    best = [c.most_common(1) for c in pf]

    # Ghép combo (Trăm + Chục + Đơn vị)
    combo = "".join(str(best[i][0][0]) for i in range(3))
    tong_combo = sum(int(c) for c in combo)
    
    # Dự đoán Tài Xỉu
    du_doan = "TÀI" if tong_combo >= 11 else "XỈU"
    
    return hot, cold, combo, tong_combo, du_doan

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
    # Gửi tin nhắn thông báo bắt đầu
    tg(f"🚀 <b>TOOL ĐÃ KHỞI ĐỘNG</b>\nSẽ chạy trong 1 tiếng và tự động dừng.\nChúc bạn may mắn!")
    print(f"=== BẮT ĐẦU (Dừng lúc {datetime.fromtimestamp(STOP_AT):%H:%M:%S}) ===")
    last_sent = None

    while time.time() < STOP_AT:
        try:
            cur = get_current()
            nxt = cur.get("next", {})
            nxt_issue = nxt.get("issueNumber")
            nxt_start = nxt.get("startTime", 0) / 1000.0
            now = time.time()
            secs_left = nxt_start - now

            # Chỉ gửi khi còn 5-20s trước khi ván mới bắt đầu
            if nxt_issue and nxt_issue != last_sent and 5 <= secs_left <= 20:
                hist = get_history()
                if len(hist) >= 10:
                    hot, cold, combo, tong_combo, du_doan = predict(hist)
                    
                    msg = (
                        f"🎯 <b>DỰ ĐOÁN KỲ {nxt_issue[-4:]}</b>\n"
                        f"⏰ Còn <b>{secs_left:.0f}s</b> nữa bắt đầu\n"
                        f"-------------------------\n"
                        f"👉 Dự đoán: <b>{du_doan}</b> (Tổng {tong_combo})\n"
                        f"🎲 Combo: <b>{combo}</b>\n"
                        f"🔥 Tổng hay về: {hot}\n"
                        f"❄️ Tổng lâu về: {cold}"
                    )
                    tg(msg)
                    last_sent = nxt_issue
                    print(f"[{datetime.now():%H:%M:%S}] Đã gửi {nxt_issue}")
        except Exception as e:
            print("Lỗi:", e)

        time.sleep(3)

    # Gửi tin nhắn thông báo kết thúc
    tg("🛑 <b>TOOL ĐÃ DỪNG</b>\nĐã hết 1 tiếng chạy. Nếu muốn chơi tiếp, bạn hãy vào GitHub bấm Run workflow lại nhé!")
    print("=== HẾT GIỜ, TỰ ĐỘNG DỪNG ===")

if __name__ == "__main__":
    main()
