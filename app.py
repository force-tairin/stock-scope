import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="StockScope",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={
        "Get Help": None,
        "Report a bug": None,
        "About": "StockScope — 株式割安・成長性分析ダッシュボード"
    }
)

st.markdown("""
<style>
/* ── Base ── */
html, body, [class*="css"] { font-family: 'Inter','Noto Sans JP',sans-serif; }
#MainMenu { visibility: hidden; }
footer    { visibility: hidden; }

/* ── Main container ── */
.main .block-container {
    padding-top: 0.8rem;
    padding-bottom: 3rem;
    max-width: 1280px;
}

/* ── Buttons ── */
div[data-testid="stButton"] button {
    width: 100%;
    min-height: 44px;
    border-radius: 10px;
    font-weight: 600;
    font-size: 0.88rem;
    transition: all 0.18s ease;
    border: 1px solid #3a3f5c;
}
div[data-testid="stButton"] button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(0,0,0,0.35);
    border-color: #667eea;
}
div[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(135deg,#667eea,#764ba2) !important;
    border: none !important;
    color: #fff !important;
    font-size: 1rem !important;
    letter-spacing: 0.02em;
}

/* ── Metric cards ── */
div[data-testid="stMetric"] {
    background: linear-gradient(135deg,#1a1d2e,#252940);
    border-radius: 12px;
    padding: 12px 14px;
    border: 1px solid #2e3450;
}
div[data-testid="stMetric"] label { font-size: 0.72rem !important; color: #7a84a0 !important; letter-spacing: 0.03em; }
div[data-testid="stMetricValue"]  { font-size: 1.35rem !important; font-weight: 700 !important; }
div[data-testid="stMetricDelta"]  { font-size: 0.75rem !important; }

/* ── Tabs ── */
div[data-testid="stTabs"] [data-baseweb="tab-list"] {
    gap: 4px;
    background: #12141f;
    border-radius: 10px;
    padding: 4px;
}
div[data-testid="stTabs"] [data-baseweb="tab"] {
    border-radius: 8px !important;
    padding: 8px 14px !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
}
div[data-testid="stTabs"] [aria-selected="true"] {
    background: linear-gradient(135deg,#667eea,#764ba2) !important;
    color: #fff !important;
}

/* ── Sidebar ── */
div[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#0d0f1a,#161929);
    border-right: 1px solid #2e3450;
}
div[data-testid="stSidebar"] .stButton button {
    background: #1e2130;
    text-align: left;
    padding: 10px 12px;
}

/* ── Text inputs ── */
div[data-testid="stTextInput"] input {
    border-radius: 8px !important;
    border: 1px solid #3a3f5c !important;
    background: #1a1d2e !important;
    font-size: 1rem !important;
    min-height: 44px !important;
    color: #e0e4f0 !important;
}
div[data-testid="stTextInput"] input:focus {
    border-color: #667eea !important;
    box-shadow: 0 0 0 2px rgba(102,126,234,0.25) !important;
}

/* ── Expander ── */
div[data-testid="stExpander"] {
    border-radius: 10px !important;
    border: 1px solid #2e3450 !important;
    background: #1a1d2e !important;
}

/* ── Selectbox / Slider ── */
div[data-testid="stSelectbox"] > div > div {
    border-radius: 8px !important;
    border: 1px solid #3a3f5c !important;
    background: #1a1d2e !important;
    min-height: 44px !important;
}

/* ── Rank cards ── */
.rank-card {
    background: linear-gradient(135deg,#1a1d2e,#222640);
    border-radius: 12px;
    padding: 12px 16px;
    border: 1px solid #2e3450;
    margin: 5px 0;
    transition: border-color 0.2s;
}
.rank-card:hover { border-color: #667eea; }

/* ── Score bar ── */
.sbar-bg {
    background: #252940;
    border-radius: 4px;
    height: 5px;
    overflow: hidden;
    margin: 5px 0 3px;
}

/* ── Info/Warning boxes ── */
div[data-testid="stInfo"] {
    border-radius: 10px;
    border-left: 4px solid #4da6ff;
}
div[data-testid="stWarning"] {
    border-radius: 10px;
    border-left: 4px solid #f0c040;
}
div[data-testid="stError"] {
    border-radius: 10px;
    border-left: 4px solid #ff6b6b;
}

/* ── Divider ── */
hr { border-color: #2e3450 !important; margin: 1rem 0 !important; }

/* ── Progress bar ── */
div[data-testid="stProgress"] > div > div {
    background: linear-gradient(90deg,#667eea,#00d4aa) !important;
    border-radius: 4px;
}

/* ── Caption ── */
div[data-testid="stCaptionContainer"] { color: #6b7590 !important; font-size: 0.78rem !important; }

/* ── Mobile ── */
@media (max-width: 768px) {
    .main .block-container { padding-left: 0.6rem; padding-right: 0.6rem; }
    div[data-testid="stMetricValue"] { font-size: 1.1rem !important; }
    div[data-testid="stTabs"] [data-baseweb="tab"] { padding: 7px 10px !important; font-size: 0.78rem !important; }
}
</style>
""", unsafe_allow_html=True)

# ────────────────────────────────────────────────
# 銘柄ユニバース
# ────────────────────────────────────────────────

US_POPULAR_POOL = (
    "NVDA","AAPL","TSLA","AMD","AMZN","META","MSFT","GOOGL",
    "AVGO","NFLX","JPM","PLTR","ARM","SMCI","V","CRM",
)
JP_POPULAR_POOL = (
    "7203.T","6758.T","9984.T","6861.T","8306.T",
    "7974.T","8035.T","9432.T","6501.T","4063.T",
    "7267.T","9433.T","6920.T","4519.T","7011.T",
)

# ランキング用ユニバース（米国株 約300銘柄 + 日本株 約200銘柄）
US_UNIVERSE = [
    # テクノロジー・半導体 (40)
    "AAPL","MSFT","NVDA","AVGO","ORCL","CRM","AMD","INTC","QCOM","TXN",
    "AMAT","MU","PLTR","ARM","SMCI","ADBE","NOW","CRWD","PANW","NET",
    "MRVL","KLAC","LRCX","SNPS","CDNS","ANSS","PTC","FTNT","DDOG","ZS",
    "TEAM","OKTA","HUBS","WDAY","VEEV","DOCU","ZM","TWLO","MDB","ESTC",
    # 通信サービス・メディア (15)
    "GOOGL","META","NFLX","DIS","T","VZ","SNAP","PINS","RBLX","WBD",
    "PARA","FOXA","OMC","IPG","TTWO",
    # 一般消費財・小売 (25)
    "AMZN","TSLA","HD","MCD","NKE","LOW","BKNG","SBUX","F","GM",
    "TGT","LULU","ETSY","EBAY","ROST","TJX","DG","DLTR","BBY","W",
    "CVNA","RCL","CCL","MAR","EXPE",
    # 生活必需品 (15)
    "WMT","PG","KO","PEP","COST","PM","CL","MDLZ","GIS","K",
    "CAG","SJM","HRL","MKC","CHD",
    # ヘルスケア・医薬品 (30)
    "JNJ","UNH","LLY","PFE","ABBV","MRK","TMO","AMGN","CVS","MDT",
    "BMY","GILD","ISRG","REGN","VRTX","BIIB","ILMN","IQV","A","DGX",
    "LH","HCA","CNC","MOH","ELV","HUM","DVA","ZTS","IDXX","DXCM",
    # 金融・保険・資産運用 (30)
    "JPM","V","MA","BAC","WFC","GS","MS","BLK","AXP","SCHW",
    "C","CB","PGR","TRV","MET","AFL","ALL","AIG","HIG","BK",
    "STT","NTRS","FIS","FI","GPN","PYPL","SQ","COIN","BX","KKR",
    # エネルギー (15)
    "XOM","CVX","COP","SLB","OXY","PSX","MPC","VLO","EOG","PXD",
    "HAL","BKR","DVN","FANG","MRO",
    # 資本財・航空宇宙・防衛 (25)
    "CAT","BA","GE","HON","RTX","LMT","UPS","MMM","FDX","DE",
    "ETN","EMR","ROK","PH","ITW","IR","AME","CARR","OTIS","GD",
    "NOC","HII","LHX","TDG","AXON",
    # 素材・化学 (10)
    "LIN","APD","SHW","ECL","PPG","ALB","NEM","FCX","NUE","VMC",
    # 不動産・インフラ (10)
    "AMT","PLD","EQIX","CCI","PSA","EXR","WELL","DLR","O","CBRE",
    # 公益・通信インフラ (8)
    "NEE","DUK","SO","D","AEP","EXC","SRE","WEC",
    # テック新興・EV・フィンテック (12)
    "UBER","ABNB","SNOW","SHOP","RIVN","LCID","IONQ","MSTR",
    "HOOD","SOFI","RDFN","OPEN",
    # 分析・データ・クラウド (10)
    "MSCI","SPGI","MCO","ICE","CME","NDAQ","VRSK","CSGP","CPRT","GDDY",
]
# 重複を除去
US_UNIVERSE = list(dict.fromkeys(US_UNIVERSE))

JP_UNIVERSE = [
    # 自動車・輸送機器 (12)
    "7203.T","7267.T","7201.T","7269.T","7270.T","7261.T","7751.T","7013.T",
    "7242.T","7211.T","6902.T","7259.T",
    # 電機・精密機器 (18)
    "6758.T","6501.T","6752.T","6971.T","6702.T","6701.T","6762.T","6724.T",
    "6645.T","6506.T","7735.T","6326.T","6471.T","6473.T","6361.T","6301.T",
    "7741.T","7762.T",
    # 半導体・製造装置 (15)
    "6861.T","8035.T","6920.T","6594.T","6723.T","6857.T","6146.T","4062.T",
    "6526.T","6440.T","6963.T","4543.T","6779.T","3436.T","6965.T",
    # テクノロジー・IT・ゲーム (18)
    "9984.T","4689.T","3659.T","9613.T","4307.T","9843.T","4755.T","3092.T",
    "7974.T","9766.T","7832.T","9697.T","3765.T","4385.T","4369.T","2413.T",
    "3673.T","4726.T",
    # 通信 (5)
    "9432.T","9433.T","9434.T","6954.T","9437.T",
    # 金融・銀行・証券・保険 (20)
    "8306.T","8316.T","8411.T","8604.T","8309.T","8601.T","8750.T","8725.T",
    "8630.T","8766.T","8795.T","8593.T","7186.T","8303.T","8331.T","8354.T",
    "8698.T","8697.T","8002.T","8053.T",
    # 医薬品・ヘルスケア (16)
    "4519.T","4568.T","4523.T","4502.T","4503.T","4507.T","4578.T","4901.T",
    "4506.T","4151.T","4536.T","4530.T","4540.T","4547.T","4560.T","4564.T",
    # 化学・素材 (15)
    "4063.T","4183.T","4188.T","4452.T","4911.T","4005.T","6981.T","4021.T",
    "4004.T","4042.T","4208.T","4217.T","4480.T","4109.T","4043.T",
    # 鉄鋼・非鉄金属 (8)
    "5401.T","5411.T","5713.T","5802.T","5406.T","5703.T","5706.T","5707.T",
    # エネルギー・電力・ガス (10)
    "7011.T","1605.T","5019.T","9531.T","9502.T","9501.T","9503.T","9504.T",
    "5020.T","1662.T",
    # 機械・重工業 (10)
    "6367.T","6504.T","7012.T","6302.T","6305.T","6103.T","6315.T","6841.T",
    "6113.T","7013.T",
    # 商社 (8)
    "8058.T","8031.T","8001.T","8002.T","8053.T","8015.T","8016.T","8011.T",
    # 小売・食品・飲料 (14)
    "9983.T","3382.T","8267.T","2802.T","2914.T","2503.T","2502.T","2282.T",
    "2269.T","2579.T","3099.T","8028.T","7453.T","2698.T",
    # 不動産・建設 (10)
    "8801.T","8802.T","1925.T","1928.T","1808.T","1803.T","1801.T","1802.T",
    "8830.T","3003.T",
    # 運輸・物流 (8)
    "9022.T","9020.T","9101.T","9064.T","9107.T","9021.T","9005.T","9008.T",
    # 農業・水産・その他 (6)
    "1332.T","2281.T","1301.T","2002.T","2809.T","2871.T",
]
# 不正なティッカーを除去し重複を取り除く（目標約200銘柄）
JP_UNIVERSE = list(dict.fromkeys([t for t in JP_UNIVERSE if t.endswith(".T") and t[:-2].isdigit()]))

# セクター別バリュエーション基準 (PE_割安上限, PE_適正上限, PE_割高下限, PBR_割高下限)
SECTOR_PE_THRESHOLDS = {
    "Technology":            (25, 45, 75, 12),
    "Communication Services":(15, 30, 50,  8),
    "Consumer Cyclical":     (14, 25, 40,  6),
    "Consumer Defensive":    (14, 22, 32,  5),
    "Financial Services":    ( 8, 14, 22,  2),
    "Healthcare":            (16, 28, 45,  6),
    "Energy":                ( 8, 14, 22,  3),
    "Industrials":           (14, 22, 35,  4),
    "Basic Materials":       (10, 16, 25,  3),
    "Real Estate":           (20, 35, 55,  3),
    "Utilities":             (14, 20, 28,  2),
}
_DEFAULT_PE = (15, 25, 40, 5)

# セクター別プール
SECTOR_POOLS: dict[str, list[str]] = {
    "Technology":             ["NVDA","AAPL","MSFT","AMD","AVGO","ORCL","CRM","PLTR","ARM","SMCI"],
    "Communication Services": ["META","GOOGL","NFLX","DIS","SNAP","PINS","RBLX"],
    "Consumer Cyclical":      ["AMZN","TSLA","NKE","MCD","HD","SBUX","BKNG"],
    "Financial Services":     ["JPM","V","MA","BAC","GS","MS","BRK-B"],
    "Healthcare":             ["JNJ","UNH","LLY","PFE","ABBV","MRK","AMGN"],
    "Energy":                 ["XOM","CVX","COP","SLB","OXY"],
    "Industrials":            ["CAT","BA","GE","HON","RTX","LMT"],
    "Consumer Defensive":     ["WMT","PG","KO","PEP","COST","PM"],
    "Basic Materials":        ["LIN","APD","NEM","FCX"],
    "Real Estate":            ["AMT","PLD","EQIX","SPG"],
    "Utilities":              ["NEE","DUK","SO","D"],
    "Consumer Cyclical_JP":   ["7203.T","7267.T","7201.T","7269.T","7270.T"],
    "Technology_JP":          ["9984.T","6861.T","8035.T","6920.T","4307.T","3659.T"],
    "Electronic Technology_JP":["6758.T","6501.T","6752.T","6971.T","6594.T"],
    "Finance_JP":             ["8306.T","8316.T","8411.T","8309.T","8604.T"],
    "Communication_JP":       ["9432.T","9433.T","9434.T","4689.T"],
    "Pharma_JP":              ["4519.T","4568.T","4523.T","4502.T"],
    "Energy_JP":              ["7011.T","5019.T","1605.T","9531.T"],
}

JP_NAMES: dict[str, str] = {
    # 自動車・輸送機器
    "7203.T":"トヨタ自動車",     "7267.T":"本田技研工業",
    "7201.T":"日産自動車",       "7269.T":"スズキ",
    "7270.T":"SUBARU",           "7261.T":"マツダ",
    "7751.T":"キヤノン",         "6301.T":"コマツ",
    # 電機・精密機器
    "6758.T":"ソニーグループ",   "6501.T":"日立製作所",
    "6752.T":"パナソニック",     "6971.T":"京セラ",
    "6702.T":"富士通",           "6701.T":"NEC",
    "6762.T":"TDK",              "6724.T":"セイコーエプソン",
    "6645.T":"オムロン",         "6506.T":"安川電機",
    "7735.T":"SCREENホールディングス","6326.T":"クボタ",
    # 半導体・製造装置
    "6861.T":"キーエンス",       "8035.T":"東京エレクトロン",
    "6920.T":"レーザーテック",   "6594.T":"ニデック",
    "6723.T":"ルネサスエレクトロニクス","6857.T":"アドバンテスト",
    "6146.T":"ディスコ",         "4062.T":"イビデン",
    # テクノロジー・IT
    "9984.T":"ソフトバンクG",    "4689.T":"LINEヤフー",
    "3659.T":"ネクソン",         "9613.T":"NTTデータ",
    "4307.T":"野村総合研究所",   "9843.T":"ニトリHD",
    "4755.T":"楽天グループ",     "3092.T":"ZOZO",
    # 通信
    "9432.T":"NTT",              "9433.T":"KDDI",
    "9434.T":"ソフトバンク",     "6954.T":"ファナック",
    # 金融・証券
    "8306.T":"三菱UFJ FG",       "8316.T":"三井住友FG",
    "8411.T":"みずほFG",         "8604.T":"野村HD",
    "8309.T":"三井住友トラスト", "8601.T":"大和証券グループ",
    "8750.T":"第一生命HD",       "8725.T":"MS&ADインシュアランス",
    "8630.T":"SOMPOホールディングス",
    # ゲーム・エンタメ
    "7974.T":"任天堂",           "9766.T":"コナミグループ",
    "7832.T":"バンダイナムコHD", "9697.T":"カプコン",
    # 医薬品・ヘルスケア
    "4519.T":"中外製薬",         "4568.T":"第一三共",
    "4523.T":"エーザイ",         "4502.T":"武田薬品工業",
    "4503.T":"アステラス製薬",   "4507.T":"塩野義製薬",
    "4578.T":"大塚HD",           "4901.T":"富士フイルムHD",
    # 化学
    "4063.T":"信越化学工業",     "4183.T":"三井化学",
    "4188.T":"三菱ケミカルG",    "4452.T":"花王",
    "4911.T":"資生堂",           "4005.T":"住友化学",
    "6981.T":"村田製作所",
    # 鉄鋼・非鉄金属
    "5401.T":"日本製鉄",         "5411.T":"JFEホールディングス",
    "5713.T":"住友金属鉱山",     "5802.T":"住友電気工業",
    "5406.T":"神戸製鋼所",
    # エネルギー・資源
    "7011.T":"三菱重工業",       "1605.T":"INPEX",
    "5019.T":"出光興産",         "9531.T":"東京ガス",
    "9502.T":"中部電力",
    # 機械・重工業
    "6367.T":"ダイキン工業",     "6504.T":"富士電機",
    # 商社
    "8058.T":"三菱商事",         "8031.T":"三井物産",
    "8001.T":"伊藤忠商事",       "8002.T":"丸紅",
    "8053.T":"住友商事",
    # 小売・食品
    "9983.T":"ファーストリテイリング","3382.T":"セブン&アイHD",
    "8267.T":"イオン",           "2802.T":"味の素",
    "2914.T":"日本たばこ産業",   "2503.T":"キリンHD",
    "2502.T":"アサヒグループHD",
    # 不動産・建設
    "8801.T":"三井不動産",       "8802.T":"三菱地所",
    "1925.T":"大和ハウス工業",   "1928.T":"積水ハウス",
    # 運輸・インフラ
    "9022.T":"東海旅客鉄道",     "9020.T":"東日本旅客鉄道",
    "9101.T":"日本郵船",         "9064.T":"ヤマトHD",
    # 保険
    "8766.T":"東京海上HD",
    # 自動車・部品（追加）
    "7013.T":"IHI",              "7242.T":"カヤバ",
    "7211.T":"三菱自動車",       "6902.T":"デンソー",
    "7259.T":"アイシン",
    # 電機・精密（追加）
    "6471.T":"NSK",              "6473.T":"ジェイテクト",
    "6361.T":"荏原製作所",       "7741.T":"HOYA",
    "7762.T":"シチズン時計",
    # 半導体・製造装置（追加）
    "6526.T":"ソシオネクスト",   "6440.T":"JUKI",
    "6963.T":"ローム",           "4543.T":"テルモ",
    "6779.T":"日本電波工業",     "3436.T":"SUMCO",
    "6965.T":"浜松ホトニクス",
    # テクノロジー・IT（追加）
    "3765.T":"ガンホーオンライン","4385.T":"メルカリ",
    "4369.T":"トリケミカル研究所","2413.T":"エムスリー",
    "3673.T":"ブロードリーフ",   "4726.T":"ソフトバンクテクノロジー",
    # 通信（追加）
    "9437.T":"NTTドコモ",
    # 金融（追加）
    "8795.T":"T&Dホールディングス","8593.T":"三菱HCキャピタル",
    "7186.T":"コンコルディアFG",  "8303.T":"新生銀行",
    "8331.T":"千葉銀行",          "8354.T":"ふくおかFG",
    "8698.T":"マネックスグループ","8697.T":"日本取引所グループ",
    # 医薬品（追加）
    "4506.T":"大日本住友製薬",   "4151.T":"協和キリン",
    "4536.T":"参天製薬",         "4530.T":"久光製薬",
    "4540.T":"ツムラ",           "4547.T":"キッセイ薬品",
    "4560.T":"ナノキャリア",     "4564.T":"オンコセラピー",
    # 化学（追加）
    "4021.T":"日産化学",         "4004.T":"昭和電工",
    "4042.T":"東ソー",           "4208.T":"宇部興産",
    "4217.T":"日立化成",         "4480.T":"メドレー",
    "4109.T":"ステラケミファ",   "4043.T":"トクヤマ",
    # 鉄鋼・非鉄（追加）
    "5703.T":"日本軽金属HD",     "5706.T":"三菱マテリアル",
    "5707.T":"東邦金属",
    # エネルギー（追加）
    "9501.T":"東京電力HD",       "9503.T":"関西電力",
    "9504.T":"中国電力",         "5020.T":"ENEOSホールディングス",
    "1662.T":"石油資源開発",
    # 機械・重工業（追加）
    "7012.T":"川崎重工業",       "6302.T":"住友重機械工業",
    "6305.T":"日立建機",         "6103.T":"オークマ",
    "6315.T":"TOWA",              "6841.T":"横河電機",
    "6113.T":"アマダ",
    # 商社（追加）
    "8015.T":"豊田通商",         "8016.T":"オンワードHD",
    "8011.T":"三陽商会",
    # 小売・食品（追加）
    "2282.T":"日本ハム",         "2269.T":"明治HD",
    "2579.T":"コカ・コーラBJH", "3099.T":"三越伊勢丹HD",
    "8028.T":"ファミリーマート",  "7453.T":"良品計画",
    "2698.T":"キャンドゥ",
    # 不動産・建設（追加）
    "1808.T":"長谷工コーポレーション","1803.T":"清水建設",
    "1801.T":"大成建設",          "1802.T":"大林組",
    "8830.T":"住友不動産",        "3003.T":"ヒューリック",
    # 運輸・物流（追加）
    "9107.T":"川崎汽船",          "9021.T":"西日本旅客鉄道",
    "9005.T":"東急",              "9008.T":"京王電鉄",
    # 農業・水産・その他
    "1332.T":"日本水産",          "2281.T":"プリマハム",
    "1301.T":"極洋",              "2002.T":"日清製粉G",
    "2809.T":"キユーピー",        "2871.T":"ニチレイ",
}

# ────────────────────────────────────────────────
# ヘルパー関数
# ────────────────────────────────────────────────

def safe(val, fmt=".1f", fallback="N/A"):
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return fallback
    try:
        return f"{val:{fmt}}"
    except Exception:
        return fallback

def get_info(ticker_str: str):
    for attempt in range(3):
        try:
            t = yf.Ticker(ticker_str)
            info = t.info
            if info:
                return info, t
        except Exception as e:
            if attempt < 2:
                time.sleep(2 ** attempt)  # 1s, 2s
            else:
                raise
    raise RuntimeError("データ取得失敗")

def get_div_yield(info: dict) -> float:
    rate  = info.get("dividendRate")
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    if rate and price and price > 0:
        return rate / price
    tay = info.get("trailingAnnualDividendYield")
    if tay and 0 < tay < 1:
        return tay
    return 0.0

def _get_ticker_name(tkr: str):
    if tkr in JP_NAMES:
        return JP_NAMES[tkr]
    try:
        info = yf.Ticker(tkr).info
        return info.get("shortName") or info.get("longName") or tkr
    except Exception:
        return tkr

@st.cache_data(ttl=3600, show_spinner=False)
def get_popular_ranked(pool: tuple, n: int = 3) -> list:
    result = []
    for tkr in pool:
        try:
            hist = yf.Ticker(tkr).history(period="5d")
            if hist.empty:
                continue
            name = _get_ticker_name(tkr)
            vol  = int(hist["Volume"].sum())
            result.append({"ticker": tkr, "name": name, "volume": vol})
        except Exception:
            pass
    result.sort(key=lambda x: x["volume"], reverse=True)
    return result[:n]

@st.cache_data(ttl=3600, show_spinner=False)
def get_sector_peers(sector, industry, current_ticker, is_jp, n=3):
    pool = []
    if is_jp:
        for key, tickers in SECTOR_POOLS.items():
            if not key.endswith("_JP"):
                continue
            key_base = key.replace("_JP","").lower()
            if any(kw in sector.lower() or kw in industry.lower()
                   for kw in key_base.split("/")):
                pool = tickers; break
        if not pool:
            pool = list(JP_POPULAR_POOL)
    else:
        pool = SECTOR_POOLS.get(sector, list(US_POPULAR_POOL))
    pool = [t for t in pool if t != current_ticker]
    result = []
    for tkr in pool[:10]:
        try:
            hist = yf.Ticker(tkr).history(period="5d")
            if hist.empty: continue
            name = _get_ticker_name(tkr)
            vol  = int(hist["Volume"].sum())
            result.append({"ticker": tkr, "name": name, "volume": vol})
        except Exception:
            pass
    result.sort(key=lambda x: x["volume"], reverse=True)
    return result[:n]

def compute_scores(info: dict) -> dict:
    sector = info.get("sector", "")
    pe_cheap, pe_fair, pe_exp, pb_exp = SECTOR_PE_THRESHOLDS.get(sector, _DEFAULT_PE)

    val_score = 50.0; reasons_val = []
    pe  = info.get("trailingPE"); fpe = info.get("forwardPE")
    pb  = info.get("priceToBook")
    ps  = info.get("priceToSalesTrailing12Months")
    div = get_div_yield(info)
    fcf = info.get("freeCashflow")
    mktcap = info.get("marketCap")

    if pe and pe > 0:
        if pe < pe_cheap:
            val_score += 20; reasons_val.append(f"PER {pe:.1f}x ── 割安（{sector or '一般'}基準 <{pe_cheap}）")
        elif pe < pe_fair:
            val_score += 5;  reasons_val.append(f"PER {pe:.1f}x ── 適正圏（{pe_cheap}〜{pe_fair}）")
        elif pe < pe_exp:
            val_score -= 5;  reasons_val.append(f"PER {pe:.1f}x ── やや割高（{pe_fair}〜{pe_exp}）")
        else:
            val_score -= 15; reasons_val.append(f"PER {pe:.1f}x ── 割高（>{pe_exp}）")
    if fpe and fpe > 0 and pe and pe > 0 and fpe < pe * 0.85:
        val_score += 10; reasons_val.append(f"来期PER {fpe:.1f}x ── 今期より大幅改善見込み")
    if pb and pb > 0:
        pb_cheap = max(0.5, pb_exp * 0.2)
        pb_fair  = pb_exp * 0.6
        if pb < pb_cheap:
            val_score += 15; reasons_val.append(f"PBR {pb:.2f}x ── 割安（セクター基準 <{pb_cheap:.1f}）")
        elif pb < pb_fair:
            val_score += 8;  reasons_val.append(f"PBR {pb:.2f}x ── 割安水準（<{pb_fair:.1f}）")
        elif pb > pb_exp:
            val_score -= 10; reasons_val.append(f"PBR {pb:.2f}x ── 割高（>{pb_exp}）")
        else:
            reasons_val.append(f"PBR {pb:.2f}x ── 適正圏")
    if ps and ps > 0:
        if ps < 1:    val_score += 10; reasons_val.append(f"PSR {ps:.2f}x ── 非常に割安（<1）")
        elif ps < 3:  val_score += 5;  reasons_val.append(f"PSR {ps:.2f}x ── 割安圏（<3）")
        elif ps > 8:  val_score -= 10; reasons_val.append(f"PSR {ps:.2f}x ── 割高（>8）")
    if fcf and mktcap and mktcap > 0:
        fcf_yield = fcf / mktcap
        if fcf < 0:
            val_score -= 12; reasons_val.append(f"FCF マイナス（{fcf/1e9:.1f}B）── キャッシュ流出注意")
        elif fcf_yield > 0.07:
            val_score += 15; reasons_val.append(f"FCF利回り {fcf_yield*100:.1f}% ── 非常に高い（>7%）")
        elif fcf_yield > 0.04:
            val_score += 10; reasons_val.append(f"FCF利回り {fcf_yield*100:.1f}% ── 良好（>4%）")
        elif fcf_yield > 0.02:
            val_score += 5;  reasons_val.append(f"FCF利回り {fcf_yield*100:.1f}% ── 標準（>2%）")
        else:
            reasons_val.append(f"FCF利回り {fcf_yield*100:.1f}% ── 低め")
    if div > 0.04:   val_score += 10; reasons_val.append(f"配当利回り {div*100:.2f}% ── 高配当（>4%）")
    elif div > 0.02: val_score += 5;  reasons_val.append(f"配当利回り {div*100:.2f}% ── 標準配当（>2%）")
    elif div > 0:    reasons_val.append(f"配当利回り {div*100:.2f}% ── 低配当")

    grw_score = 50.0; reasons_grw = []
    rev_g  = info.get("revenueGrowth"); earn_g = info.get("earningsGrowth")
    roe    = info.get("returnOnEquity"); margins = info.get("profitMargins")
    debt_eq = info.get("debtToEquity"); rec = info.get("recommendationMean")
    op_cf  = info.get("operatingCashflow"); net_inc = info.get("netIncomeToCommon")

    if rev_g is not None:
        if rev_g > 0.25:  grw_score += 20; reasons_grw.append(f"売上成長率 {rev_g*100:.1f}% ── 高成長（>25%）")
        elif rev_g > 0.1: grw_score += 10; reasons_grw.append(f"売上成長率 {rev_g*100:.1f}% ── 成長中（>10%）")
        elif rev_g > 0:   grw_score += 3;  reasons_grw.append(f"売上成長率 {rev_g*100:.1f}% ── 微成長")
        else:             grw_score -= 15; reasons_grw.append(f"売上成長率 {rev_g*100:.1f}% ── 減収 ⚠️")
    if earn_g is not None:
        if earn_g > 0.3:  grw_score += 20; reasons_grw.append(f"利益成長率 {earn_g*100:.1f}% ── 急成長（>30%）")
        elif earn_g > 0.1:grw_score += 10; reasons_grw.append(f"利益成長率 {earn_g*100:.1f}% ── 成長中（>10%）")
        elif earn_g > 0:  grw_score += 3;  reasons_grw.append(f"利益成長率 {earn_g*100:.1f}% ── 微増")
        else:             grw_score -= 10; reasons_grw.append(f"利益成長率 {earn_g*100:.1f}% ── 減益 ⚠️")
    if roe is not None:
        if roe > 0.2:     grw_score += 15; reasons_grw.append(f"ROE {roe*100:.1f}% ── 優秀（>20%）")
        elif roe > 0.1:   grw_score += 8;  reasons_grw.append(f"ROE {roe*100:.1f}% ── 良好（>10%）")
        elif roe < 0:     grw_score -= 15; reasons_grw.append(f"ROE {roe*100:.1f}% ── 赤字 ⚠️")
    if margins is not None:
        if margins > 0.2: grw_score += 10; reasons_grw.append(f"純利益率 {margins*100:.1f}% ── 高収益（>20%）")
        elif margins > 0.1:grw_score += 5; reasons_grw.append(f"純利益率 {margins*100:.1f}% ── 良好（>10%）")
        elif margins < 0: grw_score -= 10; reasons_grw.append(f"純利益率 {margins*100:.1f}% ── 赤字 ⚠️")
    # 利益の質チェック（CFvs純利益）
    if op_cf and net_inc and net_inc != 0:
        cf_quality = op_cf / abs(net_inc)
        if net_inc > 0 and cf_quality > 1.2:
            grw_score += 8; reasons_grw.append(f"CF品質 {cf_quality:.1f}x ── 利益をCFが上回る（高品質利益）")
        elif net_inc > 0 and cf_quality < 0.5:
            grw_score -= 8; reasons_grw.append(f"CF品質 {cf_quality:.1f}x ── 利益の割にCFが低い（利益品質注意）")
    # アナリスト評価（参考程度）
    if rec:
        if rec <= 1.5:    grw_score += 5;  reasons_grw.append(f"アナリスト評価 {rec:.1f} ── 強い買い推奨")
        elif rec <= 2.5:  grw_score += 3;  reasons_grw.append(f"アナリスト評価 {rec:.1f} ── 買い推奨")
        elif rec >= 4:    grw_score -= 5;  reasons_grw.append(f"アナリスト評価 {rec:.1f} ── 売り推奨")

    val_score = max(0, min(100, val_score))
    grw_score = max(0, min(100, grw_score))
    return {"value": val_score, "growth": grw_score, "total": (val_score+grw_score)/2,
            "reasons_val": reasons_val, "reasons_grw": reasons_grw}

def score_color(s):
    if s >= 65: return "#00d4aa"
    if s >= 45: return "#f0c040"
    return "#ff6b6b"

def score_label(s):
    if s >= 70: return "★ 強い買い候補"
    if s >= 60: return "◎ 買い候補"
    if s >= 50: return "○ 中立やや強気"
    if s >= 40: return "△ 中立やや弱気"
    return "✕ 要注意"

def get_roic(ticker_obj):
    """ROIC = NOPAT / 投下資本（簡易計算）"""
    try:
        fin = ticker_obj.financials
        bs  = ticker_obj.balance_sheet
        if fin is None or fin.empty or bs is None or bs.empty:
            return None
        col = fin.columns[0]
        op_rows  = [r for r in fin.index if "Operating Income" in str(r) or "Ebit" in str(r)]
        tax_rows = [r for r in fin.index if "Tax" in str(r) and "Income" in str(r)]
        eq_rows  = [r for r in bs.index  if "Stockholder" in str(r) or "Common Stock Equity" in str(r)]
        debt_rows= [r for r in bs.index  if "Total Debt" in str(r) or "Long Term Debt" in str(r)]
        cash_rows= [r for r in bs.index  if "Cash" in str(r) and "Equivalent" in str(r)]
        if not op_rows: return None
        ebit = fin.loc[op_rows[0], col]
        tax_rate = 0.25
        if tax_rows:
            try:
                pretax_rows = [r for r in fin.index if "Pretax" in str(r) or "Before Tax" in str(r)]
                if pretax_rows:
                    pretax = fin.loc[pretax_rows[0], col]
                    tax_paid = fin.loc[tax_rows[0], col]
                    if pretax and pretax != 0:
                        tax_rate = abs(tax_paid / pretax)
                        tax_rate = min(max(tax_rate, 0.1), 0.4)
            except Exception:
                pass
        nopat = ebit * (1 - tax_rate)
        bs_col = bs.columns[0]
        equity = float(bs.loc[eq_rows[0],  bs_col]) if eq_rows  else 0
        debt   = float(bs.loc[debt_rows[0], bs_col]) if debt_rows else 0
        cash   = float(bs.loc[cash_rows[0], bs_col]) if cash_rows else 0
        invested_capital = equity + debt - cash
        if invested_capital <= 0: return None
        return float(nopat / invested_capital)
    except Exception:
        return None

def get_interest_coverage(ticker_obj):
    """インタレストカバレッジ = EBIT / 支払利息"""
    try:
        fin = ticker_obj.financials
        if fin is None or fin.empty: return None
        col = fin.columns[0]
        ebit_rows = [r for r in fin.index if "Operating Income" in str(r) or "Ebit" in str(r)]
        int_rows  = [r for r in fin.index if "Interest Expense" in str(r)]
        if not ebit_rows or not int_rows: return None
        ebit = float(fin.loc[ebit_rows[0], col])
        interest = abs(float(fin.loc[int_rows[0], col]))
        if interest == 0: return None
        return ebit / interest
    except Exception:
        return None

def get_growth_trend(ticker_obj) -> dict:
    """売上・利益の成長トレンド（加速/減速）を分析"""
    try:
        fin = ticker_obj.financials
        if fin is None or fin.empty or len(fin.columns) < 3: return {}
        rev_rows = [r for r in fin.index if "Total Revenue" in str(r) or "Revenue" in str(r)]
        inc_rows = [r for r in fin.index if "Net Income" in str(r)]
        if not rev_rows: return {}
        cols = fin.columns[:4]
        rev  = [fin.loc[rev_rows[0], c] for c in cols]
        rev_yoy = []
        for i in range(len(rev)-1):
            if rev[i+1] and rev[i+1] != 0:
                rev_yoy.append((rev[i] - rev[i+1]) / abs(rev[i+1]))
        result = {"rev_yoy": rev_yoy, "years": [str(c.year) for c in cols]}
        if rev_yoy and len(rev_yoy) >= 2:
            if rev_yoy[0] > rev_yoy[1]:
                result["rev_trend"] = "加速"
            elif rev_yoy[0] < rev_yoy[1] * 0.7:
                result["rev_trend"] = "減速"
            else:
                result["rev_trend"] = "横ばい"
        if inc_rows:
            inc = [fin.loc[inc_rows[0], c] for c in cols]
            inc_yoy = []
            for i in range(len(inc)-1):
                if inc[i+1] and inc[i+1] != 0:
                    inc_yoy.append((inc[i] - inc[i+1]) / abs(inc[i+1]))
            result["inc_yoy"] = inc_yoy
        return result
    except Exception:
        return {}

# ────────────────────────────────────────────────
# ランキング計算
# ────────────────────────────────────────────────

RANKING_TTL = 6 * 3600  # 6時間キャッシュ

def _fetch_one_for_ranking(tkr: str):
    try:
        time.sleep(0.1 + 0.1 * (hash(tkr) % 5))  # 0.1〜0.5s ランダムウェイト
        info = yf.Ticker(tkr).info
        if not info or not info.get("trailingPE") and not info.get("priceToBook"):
            return None
        s = compute_scores(info)
        price   = info.get("currentPrice") or info.get("regularMarketPrice")
        prev    = info.get("regularMarketPreviousClose")
        chg     = (price - prev) / prev * 100 if price and prev and prev > 0 else None
        mktcap  = info.get("marketCap")
        pe      = info.get("trailingPE")
        pb      = info.get("priceToBook")
        div     = get_div_yield(info)
        roe     = info.get("returnOnEquity")
        rev_g   = info.get("revenueGrowth")
        return {
            "ティッカー":  tkr,
            "銘柄名":      JP_NAMES.get(tkr) or info.get("shortName") or tkr,
            "セクター":    info.get("sector") or "—",
            "市場":        "🇯🇵 日本株" if tkr.endswith(".T") else "🇺🇸 米国株",
            "総合":        round(s["total"]),
            "割安":        round(s["value"]),
            "成長":        round(s["growth"]),
            "株価":        round(price, 2) if price else None,
            "前日比%":     round(chg, 2) if chg is not None else None,
            "時価総額(B)": round(mktcap / 1e9, 1) if mktcap else None,
            "PER":         round(pe, 1) if pe else None,
            "PBR":         round(pb, 2) if pb else None,
            "配当利回%":   round(div * 100, 2),
            "ROE%":        round(roe * 100, 1) if roe else None,
            "売上成長%":   round(rev_g * 100, 1) if rev_g else None,
            "通貨":        info.get("currency", "USD"),
        }
    except Exception:
        return None

def build_ranking(universe: list, progress_bar, status_text) -> pd.DataFrame:
    total = len(universe)
    results = []
    done_count = [0]

    def fetch_with_progress(tkr):
        r = _fetch_one_for_ranking(tkr)
        done_count[0] += 1
        return r

    # 並列取得（レート制限を避けるため8スレッドに抑える）
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = list(ex.map(fetch_with_progress, universe))

    results = [r for r in futures if r is not None]
    progress_bar.progress(1.0, text="完了！")
    status_text.empty()

    df = pd.DataFrame(results)
    if not df.empty:
        df = df.sort_values("総合", ascending=False).reset_index(drop=True)
        df.index += 1
    return df

def get_or_build_ranking(universe: list, market_key: str):
    """セッションステートにキャッシュ、TTL超過で再取得"""
    df_key = f"rank_df_{market_key}"
    ts_key = f"rank_ts_{market_key}"

    cached_df = st.session_state.get(df_key)
    cached_ts = st.session_state.get(ts_key, 0)

    if cached_df is not None and (time.time() - cached_ts) < RANKING_TTL:
        return cached_df

    n = len(universe)
    st.info(f"📡 {n}銘柄のデータを取得中... 初回は約{n//10}〜{n//7}秒かかります（次回以降は6時間キャッシュ）")
    prog  = st.progress(0.0, text="取得開始...")
    stat  = st.empty()

    df = build_ranking(universe, prog, stat)
    prog.empty()

    st.session_state[df_key] = df
    st.session_state[ts_key] = time.time()
    return df

# ────────────────────────────────────────────────
# チャート関数
# ────────────────────────────────────────────────

def make_price_chart(hist, ticker_str):
    ma25 = hist["Close"].rolling(25).mean()
    ma75 = hist["Close"].rolling(75).mean()
    ma200= hist["Close"].rolling(200).mean()
    fig  = make_subplots(rows=2, cols=1, shared_xaxes=True,
                          row_heights=[0.75, 0.25], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(
        x=hist.index, open=hist["Open"], high=hist["High"],
        low=hist["Low"], close=hist["Close"], name="株価",
        increasing_line_color="#00d4aa", decreasing_line_color="#ff6b6b"
    ), row=1, col=1)
    for ma, nm, col in [(ma25,"MA25","#4da6ff"),(ma75,"MA75","#f0c040"),(ma200,"MA200","#ff9f43")]:
        fig.add_trace(go.Scatter(x=hist.index, y=ma, name=nm,
                                  line=dict(color=col, width=1.2), opacity=0.8), row=1, col=1)
    colors = ["#00d4aa" if c >= o else "#ff6b6b" for c, o in zip(hist["Close"], hist["Open"])]
    fig.add_trace(go.Bar(x=hist.index, y=hist["Volume"], name="出来高",
                          marker_color=colors, opacity=0.6), row=2, col=1)
    fig.update_layout(template="plotly_dark", height=500, title=f"{ticker_str} 株価チャート",
                       xaxis_rangeslider_visible=False, legend=dict(orientation="h", y=1.02),
                       margin=dict(l=0, r=0, t=40, b=0))
    return fig

def make_radar(scores):
    pe_n  = max(0, min(100, 100-(scores.get("pe_raw",25)-5)*2.5)) if scores.get("pe_raw") else 50
    pb_n  = max(0, min(100, 100-(scores.get("pb_raw",2)-0.5)*15))  if scores.get("pb_raw") else 50
    roe_n = min(100, (scores.get("roe_raw",0.1) or 0)*400)
    div_n = min(100, (scores.get("div_raw",0) or 0)*1500)
    cats  = ["割安度","PBR評価","成長性","ROE","配当","総合"]
    vals  = [scores["value"], pb_n, scores["growth"], roe_n, div_n, scores["total"]]
    fig   = go.Figure(go.Scatterpolar(
        r=vals+[vals[0]], theta=cats+[cats[0]], fill="toself",
        fillcolor="rgba(0,212,170,0.15)", line=dict(color="#00d4aa", width=2)
    ))
    fig.update_layout(polar=dict(radialaxis=dict(visible=True, range=[0,100],
                                                  gridcolor="#3a3f5c", color="#a0aec0"),
                                  angularaxis=dict(gridcolor="#3a3f5c")),
                       template="plotly_dark", height=360, title="総合評価レーダー",
                       margin=dict(l=20, r=20, t=40, b=20))
    return fig

def make_valuation_bar(info):
    pe = info.get("trailingPE"); fpe = info.get("forwardPE")
    pb = info.get("priceToBook"); ps  = info.get("priceToSalesTrailing12Months")
    metrics, values, benchmarks, colors = [], [], [], []
    for label, val, bench in [("PER(実績)",pe,20),("PER(予想)",fpe,18),("PBR",pb,2),("PSR",ps,3)]:
        if val and not np.isnan(val):
            metrics.append(label); values.append(round(val,2)); benchmarks.append(bench)
            colors.append("#00d4aa" if val < bench else "#ff6b6b")
    if not metrics: return None
    fig = go.Figure()
    fig.add_trace(go.Bar(name="現在値", x=metrics, y=values, marker_color=colors,
                          text=[f"{v:.2f}x" for v in values], textposition="outside"))
    fig.add_trace(go.Scatter(name="業界平均目安", x=metrics, y=benchmarks, mode="markers",
                              marker=dict(symbol="line-ew", size=20, color="#f0c040",
                                          line=dict(width=3, color="#f0c040"))))
    fig.update_layout(template="plotly_dark", height=320, title="バリュエーション指標 vs 目安",
                       yaxis_title="倍率(x)", margin=dict(l=0, r=0, t=40, b=0))
    return fig

def make_growth_chart(ticker_obj):
    try:
        fin = ticker_obj.financials
        if fin is None or fin.empty: return None
        rev_row = [r for r in fin.index if "Total Revenue" in str(r) or "Revenue" in str(r)]
        inc_row = [r for r in fin.index if "Net Income" in str(r)]
        if not rev_row: return None
        cols  = fin.columns[:4]; years = [str(c.year) for c in cols]
        rev   = [fin.loc[rev_row[0], c] / 1e9 for c in cols]
        fig   = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Bar(name="売上高(十億)", x=years, y=rev,
                              marker_color="#4da6ff", opacity=0.8), secondary_y=False)
        if inc_row:
            inc = [fin.loc[inc_row[0], c] / 1e9 for c in cols]
            fig.add_trace(go.Scatter(name="純利益(十億)", x=years, y=inc,
                                      mode="lines+markers", line=dict(color="#00d4aa", width=2.5),
                                      marker=dict(size=8)), secondary_y=True)
        fig.update_layout(template="plotly_dark", height=320, title="売上高・純利益 推移（直近4期）",
                           margin=dict(l=0, r=0, t=40, b=0))
        return fig
    except Exception: return None

def make_margin_chart(ticker_obj):
    try:
        fin = ticker_obj.financials
        if fin is None or fin.empty: return None
        rev_row   = [r for r in fin.index if "Total Revenue" in str(r)]
        gross_row = [r for r in fin.index if "Gross Profit" in str(r)]
        op_row    = [r for r in fin.index if "Operating Income" in str(r) or "Ebit" in str(r)]
        net_row   = [r for r in fin.index if "Net Income" in str(r)]
        if not rev_row: return None
        cols  = fin.columns[:4]; years = [str(c.year) for c in cols]
        rev   = [fin.loc[rev_row[0], c] for c in cols]
        traces = []
        for row, nm, col in [(gross_row,"粗利率","#4da6ff"),(op_row,"営業利益率","#f0c040"),(net_row,"純利益率","#00d4aa")]:
            if row:
                mgs = [fin.loc[row[0], c] / r * 100 if r else None for c, r in zip(cols, rev)]
                traces.append(go.Scatter(name=nm, x=years, y=mgs, mode="lines+markers",
                                          line=dict(color=col, width=2), marker=dict(size=7)))
        if not traces: return None
        fig = go.Figure(traces)
        fig.add_hline(y=0, line_dash="dash", line_color="#a0aec0", opacity=0.5)
        fig.update_layout(template="plotly_dark", height=300, title="各利益率 推移（%）",
                           yaxis_title="%", margin=dict(l=0, r=0, t=40, b=0))
        return fig
    except Exception: return None

def make_score_gauge(score, title):
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=score,
        title={"text": title, "font": {"size": 14}},
        gauge={"axis": {"range": [0,100], "tickwidth": 1},
               "bar": {"color": score_color(score)},
               "steps": [{"range":[0,40],"color":"#2d1a1a"},
                          {"range":[40,65],"color":"#2d2a1a"},
                          {"range":[65,100],"color":"#1a2d24"}],
               "threshold": {"line": {"color": "white", "width": 2}, "value": score}}
    ))
    fig.update_layout(template="plotly_dark", height=220, margin=dict(l=20,r=20,t=30,b=10))
    return fig

def make_score_dist_chart(df: pd.DataFrame):
    fig = px.histogram(df, x="総合", nbins=20, template="plotly_dark",
                        title="総合スコア分布", color_discrete_sequence=["#4da6ff"])
    fig.add_vline(x=df["総合"].mean(), line_dash="dash", line_color="#f0c040",
                  annotation_text=f"平均 {df['総合'].mean():.0f}", annotation_position="top right")
    fig.update_layout(height=280, margin=dict(l=0,r=0,t=40,b=0),
                       xaxis_title="総合スコア", yaxis_title="銘柄数")
    return fig

def make_cashflow_chart(ticker_obj):
    """キャッシュフロー3区分チャート"""
    try:
        cf = ticker_obj.cashflow
        if cf is None or cf.empty: return None
        ocf_rows  = [r for r in cf.index if "Operating" in str(r) and ("Cash" in str(r) or "Flow" in str(r))]
        inv_rows  = [r for r in cf.index if "Investing" in str(r)]
        fin_rows  = [r for r in cf.index if "Financing" in str(r)]
        capex_rows= [r for r in cf.index if "Capital Expenditure" in str(r) or "Purchase Of Property" in str(r)]
        if not ocf_rows: return None
        cols  = cf.columns[:4]
        years = [str(c.year) for c in cols]
        ocf   = [float(cf.loc[ocf_rows[0], c]) / 1e9 for c in cols]
        fig   = go.Figure()
        fig.add_trace(go.Bar(name="営業CF", x=years, y=ocf,
                              marker_color="#00d4aa", opacity=0.85))
        if inv_rows:
            inv = [float(cf.loc[inv_rows[0], c]) / 1e9 for c in cols]
            fig.add_trace(go.Bar(name="投資CF", x=years, y=inv,
                                  marker_color="#ff6b6b", opacity=0.85))
        if fin_rows:
            fin_ = [float(cf.loc[fin_rows[0], c]) / 1e9 for c in cols]
            fig.add_trace(go.Bar(name="財務CF", x=years, y=fin_,
                                  marker_color="#f0c040", opacity=0.85))
        if capex_rows:
            capex = [abs(float(cf.loc[capex_rows[0], c])) / 1e9 for c in cols]
            ocf_abs = [abs(o) for o in ocf]
            fcf   = [o - c for o, c in zip([float(cf.loc[ocf_rows[0], cc])/1e9 for cc in cols], capex)]
            fig.add_trace(go.Scatter(name="FCF", x=years, y=fcf,
                                      mode="lines+markers", line=dict(color="#4da6ff", width=2.5, dash="dot"),
                                      marker=dict(size=9, symbol="diamond")))
        fig.add_hline(y=0, line_dash="dash", line_color="#a0aec0", opacity=0.5)
        fig.update_layout(template="plotly_dark", height=340,
                           title="キャッシュフロー3区分 推移（十億）",
                           barmode="group", yaxis_title="十億",
                           margin=dict(l=0, r=0, t=40, b=0),
                           legend=dict(orientation="h", y=1.05))
        return fig
    except Exception:
        return None

def make_growth_trend_chart(ticker_obj):
    """売上・利益の成長率トレンドチャート"""
    try:
        fin = ticker_obj.financials
        if fin is None or fin.empty or len(fin.columns) < 3: return None
        rev_rows = [r for r in fin.index if "Total Revenue" in str(r) or "Revenue" in str(r)]
        inc_rows = [r for r in fin.index if "Net Income" in str(r)]
        if not rev_rows: return None
        cols  = fin.columns[:5]
        years = [str(c.year) for c in cols]
        rev   = [fin.loc[rev_rows[0], c] for c in cols]
        rev_yoy = [None]
        for i in range(1, len(rev)):
            if rev[i] and rev[i] != 0:
                rev_yoy.append((rev[i-1] - rev[i]) / abs(rev[i]) * 100)
            else:
                rev_yoy.append(None)
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            name="売上成長率(YoY%)", x=years, y=rev_yoy,
            mode="lines+markers", line=dict(color="#4da6ff", width=2.5),
            marker=dict(size=8), connectgaps=False
        ))
        if inc_rows:
            inc = [fin.loc[inc_rows[0], c] for c in cols]
            inc_yoy = [None]
            for i in range(1, len(inc)):
                if inc[i] and inc[i] != 0:
                    inc_yoy.append((inc[i-1] - inc[i]) / abs(inc[i]) * 100)
                else:
                    inc_yoy.append(None)
            fig.add_trace(go.Scatter(
                name="利益成長率(YoY%)", x=years, y=inc_yoy,
                mode="lines+markers", line=dict(color="#00d4aa", width=2.5),
                marker=dict(size=8), connectgaps=False
            ))
        fig.add_hline(y=0, line_dash="dash", line_color="#ff6b6b", opacity=0.6)
        fig.update_layout(template="plotly_dark", height=300,
                           title="成長率トレンド（加速/減速確認）",
                           yaxis_title="%", margin=dict(l=0, r=0, t=40, b=0))
        return fig
    except Exception:
        return None

def calc_rsi(close_series, period=14):
    delta = close_series.diff()
    gain  = delta.clip(lower=0).rolling(period).mean()
    loss  = (-delta.clip(upper=0)).rolling(period).mean()
    rs    = gain / loss.replace(0, float("nan"))
    return 100 - 100 / (1 + rs)

def make_price_chart_with_rsi(hist, ticker_str):
    """RSI付き株価チャート"""
    rsi  = calc_rsi(hist["Close"])
    ma25 = hist["Close"].rolling(25).mean()
    ma75 = hist["Close"].rolling(75).mean()
    ma200= hist["Close"].rolling(200).mean()
    fig  = make_subplots(rows=3, cols=1, shared_xaxes=True,
                          row_heights=[0.60, 0.20, 0.20], vertical_spacing=0.02)
    fig.add_trace(go.Candlestick(
        x=hist.index, open=hist["Open"], high=hist["High"],
        low=hist["Low"], close=hist["Close"], name="株価",
        increasing_line_color="#00d4aa", decreasing_line_color="#ff6b6b"
    ), row=1, col=1)
    for ma, nm, col in [(ma25,"MA25","#4da6ff"),(ma75,"MA75","#f0c040"),(ma200,"MA200","#ff9f43")]:
        fig.add_trace(go.Scatter(x=hist.index, y=ma, name=nm,
                                  line=dict(color=col, width=1.2), opacity=0.8), row=1, col=1)
    colors = ["#00d4aa" if c >= o else "#ff6b6b" for c, o in zip(hist["Close"], hist["Open"])]
    fig.add_trace(go.Bar(x=hist.index, y=hist["Volume"], name="出来高",
                          marker_color=colors, opacity=0.6), row=2, col=1)
    fig.add_trace(go.Scatter(x=hist.index, y=rsi, name="RSI(14)",
                              line=dict(color="#a78bfa", width=1.5)), row=3, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color="#ff6b6b", opacity=0.6, row=3, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="#00d4aa", opacity=0.6, row=3, col=1)
    fig.update_yaxes(title_text="RSI", range=[0, 100], row=3, col=1)
    fig.update_layout(template="plotly_dark", height=580, title=f"{ticker_str} 株価チャート",
                       xaxis_rangeslider_visible=False, legend=dict(orientation="h", y=1.02),
                       margin=dict(l=0, r=0, t=40, b=0))
    return fig

# ────────────────────────────────────────────────
# セッションステート初期化
# ────────────────────────────────────────────────

if "ticker_input" not in st.session_state:
    st.session_state.ticker_input = ""
if "auto_analyze" not in st.session_state:
    st.session_state.auto_analyze = False
if "page" not in st.session_state:
    st.session_state.page = "分析"
if "page_radio" not in st.session_state:
    st.session_state.page_radio = "📈 銘柄分析"

def select_ticker(t: str):
    st.session_state.ticker_input = t
    st.session_state.auto_analyze = True
    st.session_state.page = "分析"
    st.session_state.page_radio = "📈 銘柄分析"  # ラジオウィジェットの内部状態も切り替える

# ────────────────────────────────────────────────
# サイドバー
# ────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## 📈 StockScope")
    st.caption("株式割安・成長性 分析ダッシュボード")

    # ページ切替
    page = st.radio("ページ", ["📈 銘柄分析", "🏆 銘柄ランキング"],
                     key="page_radio",
                     horizontal=True)
    st.session_state.page = "分析" if page == "📈 銘柄分析" else "ランキング"

    st.markdown("---")

    if st.session_state.page == "分析":
        # 人気銘柄ランキング
        st.markdown("### 🔥 直近1週間 人気銘柄")
        st.caption("出来高上位ランキング（1時間更新）")

        st.markdown("🇺🇸 **米国株**")
        with st.spinner("取得中..."):
            us_popular = get_popular_ranked(US_POPULAR_POOL, n=3)
        medals = ["🥇","🥈","🥉"]
        for i, s in enumerate(us_popular):
            label = f"{medals[i]} **{s['ticker']}** {s['name'][:18]}"
            st.button(label, key=f"btn_us_{s['ticker']}",
                      on_click=select_ticker, args=(s["ticker"],), use_container_width=True)

        st.markdown("🇯🇵 **日本株**")
        with st.spinner("取得中..."):
            jp_popular = get_popular_ranked(JP_POPULAR_POOL, n=3)
        for i, s in enumerate(jp_popular):
            label = f"{medals[i]} **{s['ticker']}** {s['name'][:18]}"
            st.button(label, key=f"btn_jp_{s['ticker']}",
                      on_click=select_ticker, args=(s["ticker"],), use_container_width=True)

        st.markdown("---")
        st.markdown("**または直接入力**")
        st.caption("米国株: AAPL  日本株: 7203.T")
        ticker_raw = st.text_input("ティッカーシンボル",
                                    placeholder="例: AAPL / 7203.T",
                                    key="ticker_input")
        ticker_input = ticker_raw.strip().upper() if ticker_raw else ""

        st.markdown("---")
        st.markdown("**比較銘柄（任意）**")
        compare_input = st.text_input("比較ティッカー（カンマ区切り）",
                                       placeholder="例: MSFT, GOOGL").strip().upper()
        period = st.selectbox("チャート期間", ["1y","2y","5y","6mo","3mo"], index=0)
        analyze_btn = st.button("🔍 分析する", use_container_width=True, type="primary")

    else:  # ランキングページのサイドバー
        st.markdown("### 🏆 ランキング設定")
        rank_sort   = st.selectbox("並び順", ["総合スコア","割安スコア","成長スコア","配当利回%","ROE%"])
        rank_min    = st.slider("最低スコア（総合）", 0, 80, 0)
        rank_refresh= st.button("🔄 データ更新", use_container_width=True)
        if rank_refresh:
            for key in ["rank_df_us","rank_df_jp",
                        "rank_ts_us","rank_ts_jp"]:
                st.session_state.pop(key, None)
            st.rerun()
        st.markdown("---")
        st.markdown("**📌 対象銘柄について**")
        st.caption(f"🇺🇸 米国株: {len(US_UNIVERSE)}銘柄")
        st.caption(f"🇯🇵 日本株: {len(JP_UNIVERSE)}銘柄")
        st.caption("ページ内の「選定基準」で詳細確認できます")

    st.markdown("---")
    st.caption("データ: Yahoo Finance / yfinance")
    st.caption("※投資判断は自己責任でお願いします")

# ────────────────────────────────────────────────
# ランキングページ
# ────────────────────────────────────────────────

if st.session_state.page == "ランキング":
    st.markdown("# 🏆 割安・成長性 銘柄ランキング")

    # ── 銘柄選定基準の説明 ──
    with st.expander("📌 対象銘柄の選定基準（クリックで展開）", expanded=False):
        st.markdown("""
        ### 選定方針
        現在のユニバース（対象銘柄）は **「主要市場の代表的な大型株・中型株」を幅広くカバー** したものです。

        | 市場 | 銘柄数 | 選定基準 |
        |------|--------|---------|
        | 🇺🇸 米国株 | {us}銘柄 | S&P 500上位銘柄・全11セクターをカバー。テクノロジー、金融、ヘルスケア、資本財など幅広く選定 |
        | 🇯🇵 日本株 | {jp}銘柄 | 日経225・東証プライム市場から17業種にわたる代表銘柄。自動車、電機、商社、金融など網羅 |

        ### 米国株のセクター内訳
        | セクター | 主な銘柄 |
        |---------|---------|
        | テクノロジー・半導体 | NVDA, AAPL, MSFT, AMD, AVGO, AMAT, MRVL, KLAC, LRCX, SNPS |
        | ソフトウェア・クラウド | CRM, ORCL, NOW, ADBE, CRWD, PANW, NET, DDOG, ZS, WDAY |
        | 通信サービス | GOOGL, META, NFLX, DIS, T, VZ, SNAP |
        | 一般消費財・小売 | AMZN, TSLA, HD, MCD, NKE, BKNG, SBUX, LULU, ROST, TJX |
        | 生活必需品 | WMT, PG, KO, PEP, COST, PM, MDLZ, GIS |
        | ヘルスケア・バイオ | JNJ, UNH, LLY, PFE, ABBV, MRK, REGN, VRTX, ISRG, DXCM |
        | 金融・保険・資産運用 | JPM, V, MA, BAC, WFC, GS, MS, BLK, PGR, BX, KKR |
        | エネルギー | XOM, CVX, COP, SLB, OXY, EOG, HAL |
        | 資本財・防衛 | CAT, BA, GE, HON, RTX, LMT, ETN, EMR, ROK, ITW |
        | 素材・不動産・公益 | LIN, SHW, AMT, PLD, NEE, DUK |

        ### 日本株の主要業種
        自動車（トヨタ、本田）・電機（ソニー、日立）・半導体（キーエンス、東京エレクトロン）・
        金融（三菱UFJ、三井住友、東京海上）・通信（NTT、KDDI）・商社（三菱商事、伊藤忠）・
        医薬品（中外製薬、第一三共）・化学（信越化学）など各業種を幅広くカバー

        ### ⚠️ 注意事項
        - 初回読み込みには **約20〜40秒** かかります（次回以降は6時間キャッシュ）
        - データは Yahoo Finance から取得。取得できない銘柄は自動的に除外されます
        - スコアはあくまで参考指標です。実際の投資判断は財務諸表・事業内容も含めてご自身でご判断ください
        """.format(us=len(US_UNIVERSE), jp=len(JP_UNIVERSE)))

    st.markdown("---")

    # ── ソート設定（共通） ──
    sort_col_map = {
        "総合スコア":"総合","割安スコア":"割安","成長スコア":"成長",
        "配当利回%":"配当利回%","ROE%":"ROE%"
    }
    sort_col = sort_col_map.get(rank_sort, "総合")

    # ── 米国株・日本株タブ ──
    tab_us, tab_jp = st.tabs(["🇺🇸 米国株ランキング", "🇯🇵 日本株ランキング"])

    for tab, universe, mkey, flag in [
        (tab_us, US_UNIVERSE, "us", "🇺🇸"),
        (tab_jp, JP_UNIVERSE, "jp", "🇯🇵"),
    ]:
        with tab:
            df_rank = get_or_build_ranking(universe, mkey)
            if df_rank.empty:
                st.error("データを取得できませんでした。"); continue

            df_filtered = df_rank[df_rank["総合"] >= rank_min].copy()
            df_filtered = df_filtered.sort_values(sort_col, ascending=False).reset_index(drop=True)
            df_filtered.index += 1

            # サマリー
            c1,c2,c3,c4 = st.columns(4)
            c1.metric("対象銘柄数",    f"{len(df_filtered)}銘柄")
            c2.metric("平均総合スコア",f"{df_filtered['総合'].mean():.1f}")
            c3.metric("スコア70超",    f"{(df_filtered['総合']>=70).sum()}銘柄")
            c4.metric("スコア60超",    f"{(df_filtered['総合']>=60).sum()}銘柄")

            # スコア分布 + TOP5
            col_dist, col_top = st.columns([1,1])
            with col_dist:
                st.plotly_chart(make_score_dist_chart(df_filtered), use_container_width=True)
            with col_top:
                st.markdown(f"#### 🥇 {flag} 総合スコア TOP5")
                for _, row in df_filtered.head(5).iterrows():
                    sc = row["総合"]
                    sc_col = "#4caf50" if sc >= 70 else ("#ff9800" if sc >= 50 else "#e57373")
                    st.markdown(f"""
                    <div style="display:flex;align-items:center;padding:7px 12px;
                         background:#1e2130;border-radius:8px;margin:4px 0;
                         border-left:4px solid {sc_col};">
                      <span style="color:{sc_col};font-weight:700;font-size:1.1rem;min-width:36px;">{sc}</span>
                      <span style="color:#fff;font-weight:600;margin:0 8px;">{row['ティッカー']}</span>
                      <span style="color:#a0aec0;font-size:0.85rem;">{row['銘柄名'][:22]}</span>
                    </div>""", unsafe_allow_html=True)

            st.markdown("---")

            # クイック分析ボタン（上位20）
            st.markdown(f"#### ⚡ クイック分析（上位20銘柄 / {sort_col}順）")
            top20 = df_filtered.head(20)
            btn_cols = st.columns(4)
            for idx, (_, row) in enumerate(top20.iterrows()):
                sc = int(row["総合"])
                sc_col = "#4caf50" if sc >= 70 else ("#ff9800" if sc >= 50 else "#e57373")
                name_short = row["銘柄名"][:8] if row["銘柄名"] != row["ティッカー"] else ""
                with btn_cols[idx % 4]:
                    st.button(
                        f"{row['ティッカー']}  {sc}点",
                        key=f"rank_btn_{mkey}_{row['ティッカー']}",
                        on_click=select_ticker, args=(row["ティッカー"],),
                        use_container_width=True,
                        help=f"{name_short}  総合:{sc}  割安:{int(row['割安'])}  成長:{int(row['成長'])}"
                    )

            st.markdown("---")

            # フルランキング（カードレイアウト）
            st.markdown(f"#### 📋 全ランキング一覧（{len(df_filtered)}銘柄）")
            st.caption("タップ / クリックで分析ページへ")

            for rank_i, (_, row) in enumerate(df_filtered.iterrows(), 1):
                sc   = int(row["総合"])
                sc_v = int(row["割安"]); sc_g = int(row["成長"])
                sc_col = "#4caf50" if sc >= 70 else ("#ff9800" if sc >= 50 else "#e57373")
                name_disp = row["銘柄名"] if row["銘柄名"] != row["ティッカー"] else row["ティッカー"]
                sector_disp = row["セクター"][:18] if pd.notna(row["セクター"]) else "—"
                per_str = f"PER {row['PER']:.0f}x" if pd.notna(row["PER"]) else ""
                pbr_str = f"PBR {row['PBR']:.1f}x" if pd.notna(row["PBR"]) else ""
                div_str = f"配当 {row['配当利回%']:.1f}%" if pd.notna(row["配当利回%"]) and row["配当利回%"] > 0 else ""
                roe_str = f"ROE {row['ROE%']:.0f}%" if pd.notna(row["ROE%"]) else ""
                rev_str = f"増収 {row['売上成長%']:.0f}%" if pd.notna(row["売上成長%"]) and row["売上成長%"] > 0 else ""
                tags = "  ".join(t for t in [per_str, pbr_str, div_str, roe_str, rev_str] if t)
                bar_w = int(sc)

                lcol, rcol = st.columns([5, 1])
                with lcol:
                    st.markdown(f"""
<div class="rank-card">
  <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:4px;">
    <div>
      <span style="color:#6b7590;font-size:0.78rem;margin-right:6px;">#{rank_i}</span>
      <span style="color:#e0e4f0;font-size:1.05rem;font-weight:700;">{row['ティッカー']}</span>
      <span style="color:#9aa0b4;font-size:0.85rem;margin-left:8px;">{name_disp[:20]}</span>
    </div>
    <span style="color:{sc_col};font-size:1.2rem;font-weight:800;">{sc}<span style="font-size:0.7rem;color:#6b7590;">/100</span></span>
  </div>
  <div class="sbar-bg"><div style="background:{sc_col};height:5px;width:{bar_w}%;border-radius:4px;"></div></div>
  <div style="display:flex;gap:16px;margin-top:4px;flex-wrap:wrap;">
    <span style="color:#7a84a0;font-size:0.72rem;">割安 <b style="color:#4da6ff">{sc_v}</b></span>
    <span style="color:#7a84a0;font-size:0.72rem;">成長 <b style="color:#00d4aa">{sc_g}</b></span>
    <span style="color:#6b7590;font-size:0.72rem;">{sector_disp}</span>
  </div>
  <div style="color:#6b7590;font-size:0.75rem;margin-top:4px;">{tags}</div>
</div>""", unsafe_allow_html=True)
                with rcol:
                    st.button("📊", key=f"tbl_btn_{mkey}_{rank_i}_{row['ティッカー']}",
                               on_click=select_ticker, args=(row["ティッカー"],),
                               use_container_width=True,
                               help=f"{row['ティッカー']} を分析")

            ts = st.session_state.get(f"rank_ts_{mkey}", 0)
            remaining = max(0, int((RANKING_TTL - (time.time() - ts)) / 60))
            st.caption(
                f"最終更新: {time.strftime('%Y-%m-%d %H:%M', time.localtime(ts))}"
                f"  ｜  次回更新まで残り約 {remaining} 分"
            )

    st.caption("⚠️ 本ツールは情報提供を目的としており、投資助言ではありません。")
    st.stop()

# ────────────────────────────────────────────────
# 分析ページ
# ────────────────────────────────────────────────

should_analyze = analyze_btn or st.session_state.auto_analyze
if st.session_state.auto_analyze:
    st.session_state.auto_analyze = False

if not should_analyze or not ticker_input:
    st.markdown("""
<div style="text-align:center;padding:2rem 0 1rem;">
  <div style="font-size:3rem;">📈</div>
  <h1 style="font-size:2rem;font-weight:800;background:linear-gradient(135deg,#667eea,#00d4aa);
      -webkit-background-clip:text;-webkit-text-fill-color:transparent;margin:0.5rem 0;">
    StockScope
  </h1>
  <p style="color:#7a84a0;font-size:1rem;margin:0;">
    プロ指標で銘柄を多角的に分析・ランキング
  </p>
</div>
""", unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("""
<div style="background:linear-gradient(135deg,#1a1d2e,#222640);border-radius:14px;
     padding:18px;border:1px solid #2e3450;height:100%;">
  <div style="font-size:1.4rem;margin-bottom:8px;">💰 割安分析</div>
  <div style="color:#8892a4;font-size:0.88rem;line-height:1.7;">
    PER / PBR / PSR<br>
    EV/EBITDA / FCF利回り<br>
    P/FCF / 配当利回り<br>
    <b style="color:#4da6ff">セクター別の適正基準で評価</b>
  </div>
</div>""", unsafe_allow_html=True)
    with col_b:
        st.markdown("""
<div style="background:linear-gradient(135deg,#1a1d2e,#222640);border-radius:14px;
     padding:18px;border:1px solid #2e3450;height:100%;">
  <div style="font-size:1.4rem;margin-bottom:8px;">🚀 成長分析</div>
  <div style="color:#8892a4;font-size:0.88rem;line-height:1.7;">
    売上・利益成長率トレンド<br>
    ROIC / ROE / ROA<br>
    キャッシュフロー3区分<br>
    <b style="color:#00d4aa">成長の加速/減速を可視化</b>
  </div>
</div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    col_c, col_d = st.columns(2)
    with col_c:
        st.markdown("""
<div style="background:linear-gradient(135deg,#1a1d2e,#222640);border-radius:14px;
     padding:18px;border:1px solid #2e3450;">
  <div style="font-size:1.4rem;margin-bottom:8px;">📊 テクニカル</div>
  <div style="color:#8892a4;font-size:0.88rem;line-height:1.7;">
    ローソク足 + MA25/75/200<br>
    RSI(14) / 出来高分析<br>
    52週レンジポジション
  </div>
</div>""", unsafe_allow_html=True)
    with col_d:
        st.markdown("""
<div style="background:linear-gradient(135deg,#1a1d2e,#222640);border-radius:14px;
     padding:18px;border:1px solid #2e3450;">
  <div style="font-size:1.4rem;margin-bottom:8px;">🏆 ランキング</div>
  <div style="color:#8892a4;font-size:0.88rem;line-height:1.7;">
    米国株236銘柄 + 日本株190銘柄<br>
    スコア順・セクター別フィルタ<br>
    銘柄発掘に最適
  </div>
</div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.info("👈 左上のメニュー（☰）から人気銘柄をタップするか、ティッカーを入力して分析を開始してください。\n\nスマホの場合はサイドバーを開いて銘柄を選択できます。")
    st.stop()

# ── データ取得 ──
with st.spinner(f"📡 {ticker_input} のデータを取得中..."):
    try:
        info, ticker_obj = get_info(ticker_input)
        hist = ticker_obj.history(period=period)
        if hist.empty:
            st.error(f"❌ '{ticker_input}' のデータが取得できませんでした。")
            st.stop()
    except Exception as e:
        if "Too Many Requests" in str(e) or "Rate limit" in str(e).lower():
            st.error("⏳ Yahoo Finance のレート制限に達しました。30秒〜1分ほど待ってから再試行してください。")
            st.info("💡 ランキング取得の直後は特にリクエストが集中しやすいです。しばらく待ってから分析ボタンを押してください。")
        else:
            st.error(f"❌ データ取得エラー: {e}")
        st.stop()

scores = compute_scores(info)
scores["pe_raw"]  = info.get("trailingPE")
scores["pb_raw"]  = info.get("priceToBook")
scores["roe_raw"] = info.get("returnOnEquity")
scores["div_raw"] = get_div_yield(info)

name     = info.get("longName") or info.get("shortName") or ticker_input
currency = info.get("currency","USD")
price    = info.get("currentPrice") or info.get("regularMarketPrice") or (hist["Close"].iloc[-1] if not hist.empty else None)
sector   = info.get("sector","—"); industry = info.get("industry","—")
exchange = info.get("exchange","—"); country  = info.get("country","—")
is_jp    = ticker_input.endswith(".T")

# ── ヘッダー ──
prev    = info.get("regularMarketPreviousClose") or price
chg     = (price-prev)/prev*100 if price and prev else 0
chg_col = "#00d4aa" if chg >= 0 else "#ff6b6b"
chg_arrow = "▲" if chg >= 0 else "▼"
mktcap  = info.get("marketCap")
cap_str = f"{mktcap/1e12:.2f}兆" if mktcap and mktcap>=1e12 else (f"{mktcap/1e9:.1f}B" if mktcap else "—")
beta    = info.get("beta")

st.markdown(f"""
<div style="background:linear-gradient(135deg,#1a1d2e,#222a45);border-radius:16px;
     padding:18px 22px;border:1px solid #2e3450;margin-bottom:1rem;">
  <div style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:12px;">
    <div>
      <div style="color:#8892a4;font-size:0.8rem;letter-spacing:0.05em;margin-bottom:2px;">
        {exchange} · {sector}
      </div>
      <div style="font-size:1.6rem;font-weight:800;color:#e0e4f0;">{name}</div>
      <div style="color:#6b7590;font-size:0.9rem;margin-top:2px;">{ticker_input} · {industry}</div>
    </div>
    <div style="text-align:right;">
      <div style="font-size:2rem;font-weight:800;color:#e0e4f0;">
        {f"{price:,.2f}" if price else "—"} <span style="font-size:1rem;color:#6b7590;">{currency}</span>
      </div>
      <div style="color:{chg_col};font-size:1rem;font-weight:600;">
        {chg_arrow} {abs(chg):.2f}%
      </div>
      <div style="color:#6b7590;font-size:0.78rem;margin-top:4px;">
        時価総額 {cap_str} · Beta {f"{beta:.2f}" if beta else "—"}
      </div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

st.markdown("---")

# ── スコアサマリー ──
lbl = score_label(scores["total"]); clr = score_color(scores["total"])
sv  = int(scores["value"]); sg = int(scores["growth"]); st_ = int(scores["total"])

st.markdown(f"""
<div style="background:linear-gradient(135deg,#1a1d2e,#222a45);border-radius:14px;
     padding:16px 20px;border:2px solid {clr};margin-bottom:1rem;">
  <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px;">
    <div>
      <div style="font-size:1.4rem;font-weight:800;color:{clr};">{lbl}</div>
      <div style="color:#7a84a0;font-size:0.82rem;margin-top:2px;">セクター: {sector or "—"}</div>
    </div>
    <div style="display:flex;gap:20px;flex-wrap:wrap;">
      <div style="text-align:center;">
        <div style="font-size:1.8rem;font-weight:800;color:{clr};">{st_}</div>
        <div style="font-size:0.72rem;color:#7a84a0;">総合</div>
      </div>
      <div style="text-align:center;">
        <div style="font-size:1.8rem;font-weight:800;color:#4da6ff;">{sv}</div>
        <div style="font-size:0.72rem;color:#7a84a0;">割安</div>
      </div>
      <div style="text-align:center;">
        <div style="font-size:1.8rem;font-weight:800;color:#00d4aa;">{sg}</div>
        <div style="font-size:0.72rem;color:#7a84a0;">成長</div>
      </div>
    </div>
  </div>
  <div style="margin-top:12px;">
    <div style="display:flex;justify-content:space-between;font-size:0.72rem;color:#6b7590;margin-bottom:3px;">
      <span>総合スコア</span><span>{st_}/100</span>
    </div>
    <div style="background:#252940;border-radius:6px;height:8px;overflow:hidden;">
      <div style="background:{clr};height:8px;width:{st_}%;border-radius:6px;
           transition:width 0.6s ease;"></div>
    </div>
  </div>
</div>
""", unsafe_allow_html=True)

g1,g2,g3 = st.columns(3)
with g1: st.plotly_chart(make_score_gauge(scores["value"],  "💰 割安スコア"),  use_container_width=True)
with g2: st.plotly_chart(make_score_gauge(scores["total"],  "⭐ 総合スコア"),  use_container_width=True)
with g3: st.plotly_chart(make_score_gauge(scores["growth"], "🚀 成長スコア"), use_container_width=True)

# ── タブ ──
tab1,tab2,tab3,tab4 = st.tabs(["📊 チャート","💰 割安分析","🚀 成長分析","📋 根拠まとめ"])

with tab1:
    st.plotly_chart(make_price_chart_with_rsi(hist, ticker_input), use_container_width=True)
    w52h=info.get("fiftyTwoWeekHigh"); w52l=info.get("fiftyTwoWeekLow")
    avg50=info.get("fiftyDayAverage"); avg200=info.get("twoHundredDayAverage")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("52週高値",    f"{w52h:,.2f}" if w52h else "N/A",
              help="過去52週の最高値。現在値が高値圏にあるかの目安。")
    c2.metric("52週安値",    f"{w52l:,.2f}" if w52l else "N/A",
              help="過去52週の最安値。現在値が安値圏にあるかの目安。")
    c3.metric("50日移動平均", f"{avg50:,.2f}" if avg50 else "N/A",
              help="直近50日の終値平均。株価がこれを上回ると短期上昇トレンド。")
    c4.metric("200日移動平均",f"{avg200:,.2f}" if avg200 else "N/A",
              help="直近200日の終値平均。長期トレンドの基準線。")
    if price and w52h and w52l and w52h!=w52l:
        pos = (price-w52l)/(w52h-w52l)*100
        bc  = "#00d4aa" if pos<40 else ("#f0c040" if pos<70 else "#ff6b6b")
        st.markdown(f"**52週レンジ内の位置: {pos:.0f}%**（0%=安値圏、100%=高値圏）")
        st.markdown(f'<div style="background:#1e2130;border-radius:8px;height:16px;">'
                    f'<div style="background:{bc};border-radius:8px;height:16px;width:{min(pos,100):.0f}%;"></div>'
                    f'</div>', unsafe_allow_html=True)

with tab2:
    st.markdown("#### バリュエーション指標")
    pe=info.get("trailingPE"); fpe=info.get("forwardPE"); pb=info.get("priceToBook")
    ps=info.get("priceToSalesTrailing12Months"); ev_ebitda=info.get("enterpriseToEbitda")
    div_yield=get_div_yield(info); payout=info.get("payoutRatio",0) or 0
    cols=st.columns(4)
    cols[0].metric("PER（株価収益率）", f"{pe:.1f}x" if pe else "N/A",
                   help="株価÷EPS。「今の株価は1年分の利益の何倍か」\n目安: 割安<15 / 適正15〜25 / 割高>25")
    cols[1].metric("PER・来期予想",     f"{fpe:.1f}x" if fpe else "N/A",
                   help="来期予想EPS基準のPER。実績より低ければ利益改善見込み。")
    cols[2].metric("PBR（株価純資産倍率）", f"{pb:.2f}x" if pb else "N/A",
                   help="株価÷純資産。1倍割れ=解散価値以下（超割安）\n目安: 2倍以下=割安")
    cols[3].metric("PSR（株価売上高倍率）", f"{ps:.2f}x" if ps else "N/A",
                   help="株価÷売上。赤字企業にも使える割安指標。\n目安: 割安<1 / 適正1〜3 / 割高>8")
    cols2=st.columns(4)
    cols2[0].metric("EV/EBITDA", f"{ev_ebitda:.1f}x" if ev_ebitda else "N/A",
                    help="企業価値÷EBITDA。負債も含めた全体の割安度。\n目安: 10倍以下=割安")
    cols2[1].metric("配当利回り", f"{div_yield*100:.2f}%",
                    help="年間配当金÷株価×100。持つだけで受け取れる利回り。\n目安: 2%=標準 / 4%=高配当")
    cols2[2].metric("配当性向",   f"{payout*100:.1f}%" if payout else "N/A",
                    help="配当÷純利益×100。利益の何%を還元しているか。\n目安: 30〜50%=健全 / 80%超=増配余力少")
    cols2[3].metric("割安スコア", f"{scores['value']:.0f}/100",
                    delta=("割安" if scores['value']>=60 else ("割高" if scores['value']<40 else "適正")))
    # FCFメトリクス
    st.markdown("#### 💵 フリーキャッシュフロー")
    fcf_val  = info.get("freeCashflow")
    op_cf    = info.get("operatingCashflow")
    capex_v  = info.get("capitalExpenditures")
    fcf_cols = st.columns(4)
    if fcf_val and mktcap:
        fcf_yield_v = fcf_val / mktcap
        pfcf = mktcap / fcf_val if fcf_val > 0 else None
        fcf_cols[0].metric("FCF", f"{fcf_val/1e9:.2f}B {currency}",
            help="フリーキャッシュフロー=営業CF-設備投資。企業が自由に使えるキャッシュ。PERより操作困難な実態指標。")
        fcf_cols[1].metric("FCF利回り", f"{fcf_yield_v*100:.2f}%",
            help="FCF÷時価総額。高いほど割安。目安: >4%=良好 / >7%=非常に割安")
        if pfcf:
            fcf_cols[2].metric("P/FCF", f"{pfcf:.1f}x",
                help="株価÷FCF。PERより信頼性が高い割安指標。目安: <15x=割安 / >30x=割高")
    if op_cf:
        fcf_cols[3].metric("営業CF", f"{op_cf/1e9:.2f}B",
            help="本業で稼いだキャッシュ。純利益との乖離が大きければ利益の質に注意。")
    # 利益の質チェック
    net_inc_v = info.get("netIncomeToCommon")
    if op_cf and net_inc_v and net_inc_v != 0:
        cf_q = op_cf / abs(net_inc_v)
        q_color = "#00d4aa" if cf_q > 1.0 else "#ff6b6b"
        q_label = "高品質" if cf_q > 1.2 else ("要確認" if cf_q < 0.5 else "普通")
        st.markdown(f"**利益の質（営業CF/純利益）: <span style='color:{q_color}'>{cf_q:.2f}x（{q_label}）</span>**", unsafe_allow_html=True)
        st.caption("1.0x超=キャッシュが利益を上回る高品質利益 / 0.5x未満=会計上の利益がCFに反映されていない可能性")
    # 決算発表日
    earn_ts = info.get("earningsTimestamp") or info.get("earningsDate")
    if earn_ts:
        import datetime as dt
        try:
            if isinstance(earn_ts, (int, float)):
                earn_dt = dt.datetime.fromtimestamp(earn_ts)
            else:
                earn_dt = pd.Timestamp(earn_ts)
            days_to_earn = (earn_dt.date() - dt.date.today()).days
            if -30 <= days_to_earn <= 90:
                if days_to_earn < 0:
                    st.info(f"📅 直近決算: {earn_dt.strftime('%Y-%m-%d')}（{abs(days_to_earn)}日前）")
                elif days_to_earn == 0:
                    st.warning(f"📅 **本日決算発表！** {earn_dt.strftime('%Y-%m-%d')}")
                elif days_to_earn <= 14:
                    st.warning(f"📅 次回決算: **{earn_dt.strftime('%Y-%m-%d')}（{days_to_earn}日後）** ⚠️ 近日")
                else:
                    st.info(f"📅 次回決算: {earn_dt.strftime('%Y-%m-%d')}（{days_to_earn}日後）")
        except Exception:
            pass
    fig_val=make_valuation_bar(info)
    if fig_val: st.plotly_chart(fig_val, use_container_width=True)
    cr,crd=st.columns(2)
    with cr:
        st.markdown("#### 💰 割安判定の根拠")
        for r in scores["reasons_val"]:
            icon="🟢" if any(w in r for w in ["割安","解散","高配当","改善"]) else ("🔴" if "割高" in r else "🟡")
            st.markdown(f"{icon} {r}")
        if not scores["reasons_val"]: st.info("十分なデータがありません")
    with crd: st.plotly_chart(make_radar(scores), use_container_width=True)

with tab3:
    st.markdown("#### 成長指標")
    rev_g=info.get("revenueGrowth"); earn_g=info.get("earningsGrowth")
    roe=info.get("returnOnEquity"); roa=info.get("returnOnAssets")
    margins=info.get("profitMargins"); op_margins=info.get("operatingMargins")
    gross_margins=info.get("grossMargins"); debt_eq=info.get("debtToEquity")
    curr_ratio=info.get("currentRatio"); rec=info.get("recommendationMean")
    rec_key=info.get("recommendationKey","—")
    cols=st.columns(4)
    cols[0].metric("売上成長率（前年比）", f"{rev_g*100:.1f}%" if rev_g else "N/A",
                   help="前年比の売上増減率。\n目安: 高成長>25% / 成長>10% / 注意<0%")
    cols[1].metric("利益成長率（前年比）", f"{earn_g*100:.1f}%" if earn_g else "N/A",
                   help="前年比のEPS増減率。\n目安: 急成長>30% / 成長>10% / 注意<0%")
    cols[2].metric("ROE（自己資本利益率）", f"{roe*100:.1f}%" if roe else "N/A",
                   help="純利益÷自己資本×100。株主のお金でどれだけ稼ぐか。\n目安: 優秀>20% / 良好>10%")
    cols[3].metric("ROA（総資産利益率）", f"{roa*100:.1f}%" if roa else "N/A",
                   help="純利益÷総資産×100。資産の活用効率。\n目安: 優秀>10% / 良好>5%")
    cols2=st.columns(4)
    cols2[0].metric("粗利率",     f"{gross_margins*100:.1f}%" if gross_margins else "N/A",
                    help="(売上−原価)÷売上。製品の収益性。\nSaaS>70% / 製造業20〜40%")
    cols2[1].metric("営業利益率", f"{op_margins*100:.1f}%" if op_margins else "N/A",
                    help="営業利益÷売上。本業で稼ぐ力。\n目安: 優秀>20% / 良好>10%")
    cols2[2].metric("純利益率",   f"{margins*100:.1f}%" if margins else "N/A",
                    help="純利益÷売上。最終的な収益性。\n目安: 優秀>20% / 良好>10%")
    cols2[3].metric("D/Eレシオ",  f"{debt_eq:.1f}%" if debt_eq else "N/A",
                    help="負債÷自己資本×100。財務健全性。\n目安: 100%以下=健全 / 200%超=注意")
    cols3=st.columns(4)
    cols3[0].metric("流動比率",       f"{curr_ratio:.2f}" if curr_ratio else "N/A",
                    help="流動資産÷流動負債。短期の資金繰り安全度。\n目安: 1.5以上=安全")
    cols3[1].metric("アナリスト評価", f"{rec:.1f} ({rec_key})" if rec else "N/A",
                    help="アナリスト平均推奨。1=強い買い / 3=中立 / 5=強い売り")
    cols3[2].metric("成長スコア",     f"{scores['growth']:.0f}/100")
    # ROIC・インタレストカバレッジ
    roic_val   = get_roic(ticker_obj)
    ic_val     = get_interest_coverage(ticker_obj)
    trend_data = get_growth_trend(ticker_obj)
    extra_cols = st.columns(3)
    if roic_val is not None:
        roic_pct = roic_val * 100
        roic_delta = "優秀" if roic_pct > 20 else ("良好" if roic_pct > 12 else ("要注意" if roic_pct < 0 else "普通"))
        extra_cols[0].metric("ROIC（投下資本利益率）", f"{roic_pct:.1f}%", delta=roic_delta,
            help="NOPAT÷投下資本。ROEより資本配分の質を示す。競争優位の有無を測る最重要指標。\n目安: >20%=優秀（競争優位あり） / >12%=良好 / WACC割れ=価値破壊")
    if ic_val is not None:
        ic_label = "安全" if ic_val > 5 else ("注意" if ic_val > 2 else "危険")
        extra_cols[1].metric("インタレストカバレッジ", f"{ic_val:.1f}x", delta=ic_label,
            help="EBIT÷支払利息。利息を何倍賄えるか。\n目安: >5x=安全 / 2〜5x=要注意 / <2x=危険（金利上昇リスク大）")
    if trend_data.get("rev_trend"):
        trend_color = {"加速": "🟢", "減速": "🔴", "横ばい": "🟡"}
        extra_cols[2].metric("売上成長トレンド", trend_data["rev_trend"],
            help="直近の成長率が加速しているか減速しているか。成長投資では最重要。")

    # 成長率トレンドチャート
    fig_trend = make_growth_trend_chart(ticker_obj)
    if fig_trend:
        st.plotly_chart(fig_trend, use_container_width=True)
        if trend_data.get("rev_yoy"):
            yoy = trend_data["rev_yoy"]
            if len(yoy) >= 2:
                trend_icon = "📈 加速" if yoy[0] > yoy[1] else ("📉 減速" if yoy[0] < yoy[1]*0.7 else "➡️ 横ばい")
                st.caption(f"売上成長トレンド: **{trend_icon}**（直近YoY: {yoy[0]*100:.1f}% → 前期: {yoy[1]*100:.1f}%）")

    # CFチャート
    fig_cf = make_cashflow_chart(ticker_obj)
    if fig_cf:
        st.plotly_chart(fig_cf, use_container_width=True)
        st.caption("💡 良いビジネス = 営業CF(緑)↑ 投資CF(赤)↓ / FCF(青点線)が正で拡大していれば理想的")

    fig_g=make_growth_chart(ticker_obj)
    if fig_g: st.plotly_chart(fig_g, use_container_width=True)
    fig_m=make_margin_chart(ticker_obj)
    if fig_m: st.plotly_chart(fig_m, use_container_width=True)
    st.markdown("#### 🚀 成長判定の根拠")
    for r in scores["reasons_grw"]:
        icon="🟢" if any(w in r for w in ["高成長","急成長","優秀","良好","強い買い","買い推奨"]) else \
             ("🔴" if any(w in r for w in ["減収","減益","赤字","売り"]) else "🟡")
        st.markdown(f"{icon} {r}")
    if not scores["reasons_grw"]: st.info("十分なデータがありません")

with tab4:
    st.markdown("### 📋 投資判断サマリー")
    total=scores["total"]; clr=score_color(total)
    st.markdown(f"""
    <div style="padding:20px;background:linear-gradient(135deg,#1e2130,#2d3250);
         border-radius:16px;border:2px solid {clr};margin-bottom:20px;">
      <h2 style="color:{clr};margin:0;">{score_label(total)}</h2>
      <p style="color:#a0aec0;margin:4px 0 0 0;">
        割安: <b style="color:#4da6ff">{scores['value']:.0f}/100</b> ／
        成長: <b style="color:#00d4aa">{scores['growth']:.0f}/100</b> ／
        総合: <b style="color:{clr}">{total:.0f}/100</b>
      </p>
    </div>""", unsafe_allow_html=True)
    ca,cb=st.columns(2)
    with ca:
        st.markdown("#### 💰 割安性の根拠")
        for r in scores["reasons_val"]:
            icon="✅" if any(w in r for w in ["割安","解散","高配当","改善"]) else \
                 ("❌" if "割高" in r else "⚠️")
            st.markdown(f"{icon} {r}")
        if not scores["reasons_val"]: st.info("データ不足")
    with cb:
        st.markdown("#### 🚀 成長性の根拠")
        for r in scores["reasons_grw"]:
            icon="✅" if any(w in r for w in ["高成長","急成長","優秀","良好","強い買い","買い推奨"]) else \
                 ("❌" if any(w in r for w in ["減収","減益","赤字","売り"]) else "⚠️")
            st.markdown(f"{icon} {r}")
        if not scores["reasons_grw"]: st.info("データ不足")
    st.markdown("---")
    st.markdown("#### 📌 主要指標一覧")
    rows=[
        ("時価総額",   f"{info.get('marketCap',0)/1e9:.1f}B {currency}" if info.get("marketCap") else "N/A"),
        ("PER(実績)",  safe(info.get("trailingPE"),".1f")+"x"),
        ("PER(予想)",  safe(info.get("forwardPE"),".1f")+"x"),
        ("PBR",        safe(info.get("priceToBook"),".2f")+"x"),
        ("PSR",        safe(info.get("priceToSalesTrailing12Months"),".2f")+"x"),
        ("売上成長率", f"{info.get('revenueGrowth')*100:.1f}%" if info.get("revenueGrowth") else "N/A"),
        ("EPS成長率",  f"{info.get('earningsGrowth')*100:.1f}%" if info.get("earningsGrowth") else "N/A"),
        ("ROE",        f"{info.get('returnOnEquity')*100:.1f}%" if info.get("returnOnEquity") else "N/A"),
        ("純利益率",   f"{info.get('profitMargins')*100:.1f}%" if info.get("profitMargins") else "N/A"),
        ("配当利回り", f"{get_div_yield(info)*100:.2f}%"),
        ("D/Eレシオ",  safe(info.get("debtToEquity"),".1f") if info.get("debtToEquity") else "N/A"),
        ("FCF",        f"{info.get('freeCashflow')/1e9:.2f}B {currency}" if info.get("freeCashflow") else "N/A"),
        ("FCF利回り",  f"{info.get('freeCashflow')/info.get('marketCap')*100:.1f}%" if info.get("freeCashflow") and info.get("marketCap") else "N/A"),
        ("P/FCF",      f"{info.get('marketCap')/info.get('freeCashflow'):.1f}x" if info.get("freeCashflow") and info.get("freeCashflow",0) > 0 else "N/A"),
    ]
    st.dataframe(pd.DataFrame(rows, columns=["指標","値"]),
                  use_container_width=True, hide_index=True)
    if compare_input:
        tickers_cmp=[t.strip() for t in compare_input.split(",") if t.strip()]
        if tickers_cmp:
            st.markdown("---"); st.markdown("#### 🔀 比較分析")
            cmp_data=[]
            for t in [ticker_input]+tickers_cmp:
                try:
                    ci,_=get_info(t); cs=compute_scores(ci)
                    cmp_data.append({"銘柄":t,"割安スコア":round(cs["value"]),
                                     "成長スコア":round(cs["growth"]),"総合スコア":round(cs["total"]),
                                     "PER":round(ci.get("trailingPE",float("nan")),1),
                                     "PBR":round(ci.get("priceToBook",float("nan")),2),
                                     "ROE(%)":round((ci.get("returnOnEquity") or 0)*100,1)})
                except Exception: pass
            if cmp_data:
                st.dataframe(pd.DataFrame(cmp_data), use_container_width=True, hide_index=True)
                fig_cmp=px.bar(pd.DataFrame(cmp_data), x="銘柄",
                                y=["割安スコア","成長スコア","総合スコア"], barmode="group",
                                template="plotly_dark", title="スコア比較",
                                color_discrete_map={"割安スコア":"#4da6ff","成長スコア":"#00d4aa","総合スコア":"#f0c040"})
                st.plotly_chart(fig_cmp, use_container_width=True)
    st.markdown("---")
    st.caption("⚠️ 本ツールは情報提供を目的としており、投資助言ではありません。投資判断は必ずご自身でご確認ください。")

# ────────────────────────────────────────────────
# 同業界の人気銘柄
# ────────────────────────────────────────────────

st.markdown("---")
st.markdown(f"## 🏭 同業界の人気銘柄")
st.markdown(f"**セクター:** {sector} ／ **業種:** {industry}")

with st.spinner("同業界銘柄を取得中..."):
    peers = get_sector_peers(sector, industry, ticker_input, is_jp, n=3)

if peers:
    pcols = st.columns(3)
    for i, peer in enumerate(peers):
        with pcols[i]:
            try:
                pi,_=get_info(peer["ticker"])
                pp=pi.get("currentPrice") or pi.get("regularMarketPrice")
                pprev=pi.get("regularMarketPreviousClose") or pp
                pchg=(pp-pprev)/pprev*100 if pp and pprev else 0
                ppe=pi.get("trailingPE"); pdiv=get_div_yield(pi)
                ps_=compute_scores(pi); pcur=pi.get("currency","USD")
            except Exception:
                pi={}; pp=None; pchg=0; ppe=None; pdiv=0; ps_={"total":50}; pcur=""
            sc=ps_["total"]; sc_col=score_color(sc)
            st.markdown(f"""
            <div style="background:linear-gradient(135deg,#1e2130,#2d3250);
                 border-radius:12px;padding:14px;border:1px solid {sc_col};margin-bottom:8px;">
              <div style="font-size:1.1rem;font-weight:700;color:#fff;">{peer['ticker']}</div>
              <div style="font-size:0.8rem;color:#a0aec0;margin-bottom:8px;">{peer['name'][:24]}</div>
              <div style="font-size:1.4rem;font-weight:700;color:{sc_col};">スコア {sc:.0f}</div>
              <div style="font-size:0.85rem;color:#a0aec0;">
                {"株価: "+f"{pp:,.2f} {pcur}" if pp else ""}
                {"/ 前日比: "+f"{pchg:+.1f}%" if pp else ""}
              </div>
              <div style="font-size:0.85rem;color:#a0aec0;">
                {"PER: "+f"{ppe:.1f}x" if ppe else ""}
                {"/ 配当: "+f"{pdiv*100:.2f}%" if pdiv else ""}
              </div>
            </div>""", unsafe_allow_html=True)
            st.button(f"📊 {peer['ticker']} を分析",
                      key=f"peer_{peer['ticker']}_{ticker_input}",
                      on_click=select_ticker, args=(peer["ticker"],),
                      use_container_width=True)
else:
    st.info("同業界の銘柄データが取得できませんでした。")
