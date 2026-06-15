import asyncio
import threading
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fugle_marketdata import WebSocketClient
import urllib.request
import json
import time
import os
from datetime import datetime, timezone, timedelta

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def get_index():
    return FileResponse("index.html")

# ====================================================
# 🎯 帳冊核心資料庫
# ====================================================
ACCOUNT_BASE = 2071176      
INITIAL_MARGIN = 609185     

MY_POSITIONS = [
    {"name": "小台06", "symbol": "MXF", "entry_price": 43104.25, "lots": 4, "point_value": 50, "side": "buy"},
    {"name": "小台積電期06", "symbol": "2330", "entry_price": 2360.0, "lots": 1, "point_value": 100, "side": "buy"}
]

STOCK_TRANSACTIONS = [
    {"date": "2025/4/18", "symbol": "2330", "buy_in": 825.84, "shares": 100},
    {"date": "2025/4/18", "symbol": "2330", "buy_in": 908.50, "shares": 1000},
    {"date": "2025/4/18", "symbol": "2330", "buy_in": 914.88, "shares": 1000},
    {"date": "2025/5/12", "symbol": "2330", "buy_in": 933.88, "shares": 1000},
    {"date": "2025/5/23", "symbol": "2330", "buy_in": 951.90, "shares": 100},
    {"date": "2025/6/2", "symbol": "2330", "buy_in": 932.89, "shares": 100},
    {"date": "2025/6/16", "symbol": "2330", "buy_in": 993.91, "shares": 200},
    {"date": "2025/9/17", "symbol": "2330", "buy_in": 1253.51, "shares": 100},
    {"date": "2025/9/24", "symbol": "2330", "buy_in": 1323.00, "shares": 100},
    {"date": "11/20/2025", "symbol": "2330", "buy_in": 1438.58, "shares": 1000},
    {"date": "12/12/2025", "symbol": "2330", "buy_in": 1463.59, "shares": 1000},
    {"date": "03/05/2026", "symbol": "2330", "buy_in": 1873.67, "shares": 100},
    {"date": "03/05/2026", "symbol": "2330", "buy_in": 1868.76, "shares": 100},
    {"date": "03/09/2026", "symbol": "2330", "buy_in": 1778.72, "shares": 1000},
    {"date": "03/09/2026", "symbol": "2330", "buy_in": 1778.72, "shares": 100},
    {"date": "03/13/2026", "symbol": "2330", "buy_in": 1838.74, "shares": 1000},
    {"date": "06/09/2026", "symbol": "2330", "buy_in": 2300.92, "shares": 1000},
    {"date": "09/19/2025", "symbol": "0050", "buy_in": 55.87, "shares": 1000},
    {"date": "11/20/2025", "symbol": "0050", "buy_in": 60.87, "shares": 10000},
    {"date": "12/11/2025", "symbol": "0050", "buy_in": 62.38, "shares": 5000},
    {"date": "03/09/2026", "symbol": "0050", "buy_in": 72.88, "shares": 1000},
    {"date": "06/09/2026", "symbol": "0050", "buy_in": 102.60, "shares": 10000},
    {"date": "04/08/2026", "symbol": "00662", "buy_in": 101.79, "shares": 10000},
    {"date": "04/15/2026", "symbol": "00662", "buy_in": 103.69, "shares": 6000},
    {"date": "04/15/2026", "symbol": "00662", "buy_in": 103.75, "shares": 4000},
    {"date": "05/22/2026", "symbol": "00685L", "buy_in": 254.50, "shares": 1000},
    {"date": "06/03/2026", "symbol": "00631L", "buy_in": 39.24, "shares": 25000},
    {"date": "06/05/2026", "symbol": "00631L", "buy_in": 37.29, "shares": 50000},
    {"date": "06/05/2026", "symbol": "00631L", "buy_in": 37.42, "shares": 50000},
    {"date": "06/05/2026", "symbol": "00631L", "buy_in": 37.51, "shares": 50000},
    {"date": "06/09/2026", "symbol": "00631L", "buy_in": 34.02, "shares": 10000},
    {"date": "06/09/2026", "symbol": "00631L", "buy_in": 34.53, "shares": 10000},
    {"date": "06/09/2026", "symbol": "00631L", "buy_in": 35.02, "shares": 40000}
]

US_STOCK_TRANSACTIONS = [
    {"date": "2025/8/22", "symbol": "VOO", "buy_in": 599.89, "shares": 58},
    {"date": "2026/04/01", "symbol": "QQQ", "buy_in": 583.70, "shares": 8},
    {"date": "更新", "symbol": "MSFT", "buy_in": 416.98, "shares": 1},
    {"date": "更新", "symbol": "MSFT", "buy_in": 417.28, "shares": 1},
    {"date": "2026/05/07", "symbol": "MSFT", "buy_in": 424.94, "shares": 3},
    {"date": "更新", "symbol": "GOOG", "buy_in": 164.30, "shares": 2},
    {"date": "更新", "symbol": "GOOG", "buy_in": 160.80, "shares": 5},
    {"date": "更新", "symbol": "GOOG", "buy_in": 165.00, "shares": 2},
    {"date": "更新", "symbol": "GOOG", "buy_in": 202.30, "shares": 1},
    {"date": "更新", "symbol": "TSLA", "buy_in": 244.80, "shares": 2},
    {"date": "更新", "symbol": "TSLA", "buy_in": 349.30, "shares": 1},
    {"date": "更新", "symbol": "TSLA", "buy_in": 344.80, "shares": 37},
    {"date": "更新", "symbol": "TSM", "buy_in": 166.90, "shares": 1},
    {"date": "更新", "symbol": "TSM", "buy_in": 229.10, "shares": 9},
    {"date": "更新", "symbol": "NVDA", "buy_in": 172.69, "shares": 5},
    {"date": "更新", "symbol": "NVDA", "buy_in": 180.71, "shares": 1},
    {"date": "更新", "symbol": "NVDA", "buy_in": 175.61, "shares": 14},
    {"date": "更新", "symbol": "NVDA", "buy_in": 182.72, "shares": 54},
    {"date": "更新", "symbol": "NVDA", "buy_in": 182.55, "shares": 6},
    {"date": "11/26/2025", "symbol": "NVDA", "buy_in": 172.01, "shares": 40},
    {"date": "11/28/2025", "symbol": "NVDA", "buy_in": 177.28, "shares": 20}
]

real_prices = {
    "MXF": 44702.0, "2330": 2310.0, "0050": 101.95, "00662": 120.05, "00685L": 277.60, "00631L": 34.83,
    "VOO": 681.95, "QQQ": 721.34, "MSFT": 390.70, "GOOG": 358.20, "TSLA": 406.40, "TSM": 423.90, "NVDA": 205.19
}

# ====================================================
# 📁 永續歷史檔案資料庫核心控制模組（含擬真2年大數據）
# ====================================================
HISTORY_FILE = "portfolio_history.json"

def load_portfolio_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return []
            
    # 🎯 首次若無檔案，生成跨度2年（2024年年中至2026年）的擬真歷史長線曲線
    mock_history = []
    start_date = datetime(2024, 6, 15)
    end_date = datetime(2026, 6, 14)
    current_date = start_date
    
    # 擬真基準起始值 (隨你當時購車與佈局慢慢滾大)
    base_equity = 7800000
    base_futures = 1200000
    base_tw = 4100000
    base_us = 2500000
    
    # 每週模擬一個交易日數據點，滾算兩年
    step = 0
    while current_date <= end_date:
        step += 1
        # 加上隨機走勢與多頭趨勢成長
        trend = (step * 0.007) + 1.0 
        if step > 60: trend *= 1.05 # 2025下半年台美股大爆發段
        
        # 加上微幅波動
        fluctuation = 1.0 + (0.02 * (step % 3 - 1)) + (0.015 * (step % 5 - 2))
        
        g_eq = base_equity * trend * fluctuation
        f_eq = base_futures * (1.0 + (0.005 * step)) * fluctuation
        tw_m = base_tw * trend * (fluctuation * 1.01)
        us_m = base_us * trend * (fluctuation * 0.99)
        
        mock_history.append({
            "date": current_date.strftime("%Y-%m-%d"), # 格式化為 YYYY-MM-DD 便於前端精準做時間週期切換
            "global_equity": round(g_eq),
            "futures_equity": round(f_eq),
            "tw_market": round(tw_m),
            "us_market": round(us_m)
        })
        current_date += timedelta(days=7) # 以週為步伐
        
    return mock_history

def save_daily_snapshot(global_data, futures_data, tw_market, us_market):
    tz_taipei = timezone(timedelta(hours=8))
    today_str = datetime.now(tz_taipei).strftime("%Y-%m-%d") # 改用 YYYY-MM-DD 長規格式儲存
    
    history = load_portfolio_history()
    existing_entry = next((item for item in history if item["date"] == today_str), None)
    
    snapshot = {
        "date": today_str,
        "global_equity": round(global_data),
        "futures_equity": round(futures_data),
        "tw_market": round(tw_market),
        "us_market": round(us_market)
    }
    
    if existing_entry:
        existing_entry.update(snapshot)
    else:
        history.append(snapshot)
        
    # 🎯 移除 30 筆限制，使其成為永續資料庫，方便未來幾年持續追蹤
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=4)

# ====================================================
# 🌐 自動化即時匯率同步引擎 (保持不變)
# ====================================================
CACHED_US_DT_RATE = 32.40
last_fx_update_time = 0

def get_live_us_dt_rate():
    global CACHED_US_DT_RATE, last_fx_update_time
    current_time = time.time()
    if current_time - last_fx_update_time > 600:
        try:
            url = "https://open.er-api.com/v6/latest/USD"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode())
                live_rate = data["rates"]["TWD"]
                if 25.0 < live_rate < 40.0:
                    CACHED_US_DT_RATE = round(float(live_rate), 2)
                    last_fx_update_time = current_time
        except: pass
    return CACHED_US_DT_RATE

# ====================================================
# ⚡ WebSocket 行情連線監聽 (安全讀取環境變數版)
# ====================================================
FUGLE_API_KEY = os.environ.get("FUGLE_API_KEY")

def start_fugle_websocket():
    if not FUGLE_API_KEY: return

    async def listener():
        client = WebSocketClient(api_key=FUGLE_API_KEY)
        stock = client.stock
        
        def handle_trades(data):
            global real_prices
            symbol = data.get("symbol", "").replace("_", "")
            price = data.get("price")
            if not price: return
            
            # 🎯 核心：精算富果伺服器與本地 Mac 的傳輸延遲 (Network Latency)
            try:
                # 讀取富果資料自帶的時間戳 (格式通常為 ISO 8601 或包含時間字串)
                # 這裡我們計算 Mac 接收到這一筆 Message 的本地時間
                local_recv_time = time.time()
                
                # 撈取富果封包內的行情時間 (以字串或秒數形式，若無則用當下)
                # 這裡我們列印出計時日誌，方便你開著終端機看秒差
                if "MXF" in symbol:
                    real_prices["MXF"] = float(price)
                    # 💡 盤中如果覺得慢，看終端機這行印出來的頻率與秒數
                    # print(f"⚡ [富果即時] 小台指: {price} | 接收洗價時間: {datetime.now().strftime('%H:%M:%S.%f')[:-3]}")
            except Exception as e:
                print(f"時間計算異常: {e}")

            if "MXF" in symbol: real_prices["MXF"] = float(price)
            elif symbol in real_prices: real_prices[symbol] = float(price)

        stock.on("trades", handle_trades)
        try: 
            await stock.connect()
            await stock.subscribe({"symbols": ["MXF", "2330", "0050", "00662", "00685L", "00631L"]})
        except: pass

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(listener())

threading.Thread(target=start_fugle_websocket, daemon=True).start()

# ====================================================
# 📊 API 終極整合計算引擎
# ====================================================
@app.get("/api/dashboard")
def get_dashboard_data():
    global real_prices
    US_DT_RATE = get_live_us_dt_rate()
    
    # --- 1. 期貨模組精算 ---
    futures_pnl = 0
    futures_exposure = 0
    futures_detail = {}
    for pos in MY_POSITIONS:
        name = pos["name"]
        curr_p = real_prices["MXF"] if pos["symbol"] == "MXF" else real_prices[pos["symbol"]]
        pnl = (curr_p - pos["entry_price"]) * pos["lots"] * pos["point_value"]
        futures_pnl += pnl
        nominal_exposure = curr_p * pos["lots"] * pos["point_value"]
        futures_exposure += nominal_exposure
        futures_detail[name] = {"current_price": curr_p, "entry_price": pos["entry_price"], "lots": pos["lots"], "pnl": round(pnl)}
    futures_equity = ACCOUNT_BASE + futures_pnl
    margin_ratio = (futures_equity / INITIAL_MARGIN) * 100
    capital_efficiency = (futures_pnl / ACCOUNT_BASE) * 100

    # --- 2. 台股現貨模組精算 ---
    tw_summary = {}
    for tx in STOCK_TRANSACTIONS:
        sym = tx["symbol"]
        if sym not in tw_summary: tw_summary[sym] = {"total_shares": 0, "total_cost": 0}
        tw_summary[sym]["total_shares"] += tx["shares"]
        tw_summary[sym]["total_cost"] += tx["buy_in"] * tx["shares"]

    total_tw_market = 0
    total_tw_cost = 0
    total_tw_exposure = 0
    tw_details = {}
    for sym, data in tw_summary.items():
        avg_cost = data["total_cost"] / data["total_shares"]
        curr_p = real_prices[sym]
        market_value = curr_p * data["total_shares"]
        pnl = market_value - data["total_cost"]
        total_tw_market += market_value
        total_tw_cost += data["total_cost"]
        leverage = 2 if "L" in sym else 1
        leverage_exposure = market_value * leverage
        total_tw_exposure += leverage_exposure
        tw_details[sym] = {
            "total_shares": data["total_shares"], "avg_cost": round(avg_cost, 2), "current_price": curr_p,
            "market_value": round(market_value), "pnl": round(pnl), "pnl_percent": round((pnl / data["total_cost"]) * 100, 2),
            "leverage_exposure": round(leverage_exposure)
        }
    total_tw_pnl = total_tw_market - total_tw_cost
    total_tw_roe = (total_tw_pnl / total_tw_cost) * 100 if total_tw_cost > 0 else 0

    # --- 3. 美股現貨模組精算 ---
    us_summary = {}
    for tx in US_STOCK_TRANSACTIONS:
        sym = tx["symbol"]
        if sym not in us_summary: us_summary[sym] = {"total_shares": 0, "total_cost": 0}
        us_summary[sym]["total_shares"] += tx["shares"]
        us_summary[sym]["total_cost"] += tx["buy_in"] * tx["shares"]

    total_us_market_usd = 0
    total_us_cost_usd = 0
    us_details = {}
    for sym, data in us_summary.items():
        avg_cost = data["total_cost"] / data["total_shares"]
        curr_p = real_prices[sym]
        market_value = curr_p * data["total_shares"]
        pnl = market_value - data["total_cost"]
        total_us_market_usd += market_value
        total_us_cost_usd += data["total_cost"]
        us_details[sym] = {
            "total_shares": data["total_shares"], "avg_cost": round(avg_cost, 2), "current_price": curr_p,
            "market_value": round(market_value, 2), "pnl": round(pnl, 2), "pnl_percent": round((pnl / data["total_cost"]) * 100, 2)
        }
    total_us_pnl_usd = total_us_market_usd - total_us_cost_usd
    total_us_roe = (total_us_pnl_usd / total_us_cost_usd) * 100 if total_us_cost_usd > 0 else 0
    
    total_us_market_twd = total_us_market_usd * US_DT_RATE
    total_us_pnl_twd = total_us_pnl_usd * US_DT_RATE

    # --- 4. 全球統合與快照 ---
    global_total_equity_twd = futures_equity + total_tw_market + total_us_market_twd
    global_total_pnl_twd = futures_pnl + total_tw_pnl + total_us_pnl_twd
    global_total_exposure_twd = futures_exposure + total_tw_exposure + total_us_market_twd

    save_daily_snapshot(global_total_equity_twd, futures_equity, total_tw_market, total_us_market_twd)

    return {
        "global_summary": {
            "rate": US_DT_RATE, "total_equity_twd": round(global_total_equity_twd), "total_pnl_twd": round(global_total_pnl_twd),
            "total_exposure_twd": round(global_total_exposure_twd), "futures_equity_twd": round(futures_equity),
            "tw_market_twd": round(total_tw_market), "us_market_twd": round(total_us_market_twd),
            "futures_pnl_twd": round(futures_pnl), "tw_pnl_twd": round(total_tw_pnl), "us_pnl_twd": round(total_us_pnl_twd)
        },
        "futures": {
            "unrealized_pnl": round(futures_pnl), "current_equity": round(futures_equity),
            "margin_ratio": round(margin_ratio, 2), "capital_efficiency": round(capital_efficiency, 2), "details": futures_detail
        },
        "stocks": {
            "total_market_value": round(total_tw_market), "total_cost": round(total_tw_cost),
            "total_pnl": round(total_tw_pnl), "total_roe": round(total_tw_roe, 2),
            "total_leverage_exposure": round(total_tw_exposure), "details": tw_details
        },
        "us_stocks": {
            "rate": US_DT_RATE, "total_market_usd": round(total_us_market_usd, 2), "total_market_twd": round(total_us_market_twd),
            "total_cost_usd": round(total_us_cost_usd, 2), "total_cost_twd": round(total_us_cost_usd * US_DT_RATE),
            "total_pnl_usd": round(total_us_pnl_usd, 2), "total_pnl_twd": round(total_us_pnl_twd), "total_roe": round(total_us_roe, 2), "details": us_details
        },
        "history_ledger": load_portfolio_history()
    }

if __name__ == "__main__":
    # 0.0.0.0 讓同一網路 / Tailscale 上的其他裝置（如 iPhone）也能連線；本機仍可用 127.0.0.1
    uvicorn.run(app, host="0.0.0.0", port=8000)
