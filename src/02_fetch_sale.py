# src/02_fetch_sale.py

# ✅ HTTP 요청을 보내기 위해 requests를 불러온다
import requests

# ✅ 환경변수(.env)를 읽기 위해 dotenv를 불러온다
from dotenv import load_dotenv

# ✅ OS 환경변수 읽기 위해 os를 불러온다
import os

# ✅ 파일/폴더 경로 관리를 위해 Path를 불러온다
from pathlib import Path

# ✅ CSV를 읽고 쓰기 위해 pandas를 불러온다
import pandas as pd

# ✅ XML 응답을 파싱하기 위해 ElementTree를 불러온다
import xml.etree.ElementTree as ET

# ✅ 진행률 표시를 위해 tqdm를 불러온다
from tqdm import tqdm

# ✅ 잠깐 쉬기(호출 제한 방지)를 위해 time을 불러온다
import time

# ---------------------------------------------
# 1) 기본 세팅
# ---------------------------------------------

# ✅ .env 파일을 로드한다
load_dotenv()

# ✅ 서비스키와 매매 URL을 환경변수에서 읽는다
SERVICE_KEY = os.getenv("MOLIT_SERVICE_KEY")
TRADE_URL = os.getenv("APT_TRADE_URL")

# ✅ 서비스키가 없으면 바로 에러로 멈춘다
if not SERVICE_KEY:
    raise ValueError("MOLIT_SERVICE_KEY가 .env에 없습니다.")

# ✅ URL이 없거나 https로 시작하지 않으면 바로 에러로 멈춘다
if not TRADE_URL or not TRADE_URL.startswith(("http://", "https://")):
    raise ValueError("APT_TRADE_URL이 .env에 없거나 http(s):// 로 시작하지 않습니다.")

# ✅ 프로젝트 루트 경로를 잡는다
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ✅ 시군구 코드 리스트 파일 경로를 잡는다
REGION_LIST_PATH = PROJECT_ROOT / "data" / "processed" / "region_list.csv"

# ✅ raw 저장 폴더 경로를 잡는다
RAW_DIR = PROJECT_ROOT / "data" / "raw" / "sale"

# ✅ 로그 저장 경로를 잡는다
LOG_PATH = PROJECT_ROOT / "data" / "raw" / "sale_fetch_log.csv"

# ✅ 폴더가 없으면 만든다
RAW_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------
# 2) 수집 기간 설정 (3년)
# ---------------------------------------------

# ✅ 수집 시작 월(YYYYMM)을 지정한다
START_YM = "202301"

# ✅ 수집 종료 월(YYYYMM)을 지정한다
END_YM = "202512"

# ---------------------------------------------
# 3) 유틸 함수: 월 리스트 만들기
# ---------------------------------------------

def make_month_list(start_ym: str, end_ym: str):
    # ✅ 시작/종료를 연/월로 쪼갠다
    sy, sm = int(start_ym[:4]), int(start_ym[4:])
    ey, em = int(end_ym[:4]), int(end_ym[4:])

    # ✅ 결과를 담을 리스트를 만든다
    months = []

    # ✅ 현재 연/월을 시작값으로 둔다
    y, m = sy, sm

    # ✅ 종료 연/월까지 반복한다
    while (y < ey) or (y == ey and m <= em):
        # ✅ YYYYMM 문자열로 만들어 리스트에 넣는다
        months.append(f"{y:04d}{m:02d}")

        # ✅ 다음 달로 이동한다
        m += 1
        if m == 13:
            m = 1
            y += 1

    # ✅ 완성된 월 리스트를 반환한다
    return months

# ✅ 월 리스트를 만든다
MONTHS = make_month_list(START_YM, END_YM)

# ---------------------------------------------
# 4) 유틸 함수: XML에서 totalCount, items 파싱
# ---------------------------------------------

def parse_xml(xml_text: str):
    # ✅ XML 문자열을 파싱해서 루트 객체를 만든다
    root = ET.fromstring(xml_text)

    # ✅ header에서 resultCode/resultMsg를 읽는다
    result_code = root.findtext(".//resultCode")
    result_msg = root.findtext(".//resultMsg")

    # ✅ body에서 totalCount를 읽는다 (없으면 0 처리)
    total_count_text = root.findtext(".//totalCount")
    total_count = int(total_count_text) if total_count_text and total_count_text.isdigit() else 0

    # ✅ item들을 모두 찾는다
    items = []
    for item in root.findall(".//item"):
        # ✅ item의 자식 태그들을 dict로 만든다
        row = {}
        for child in list(item):
            row[child.tag] = child.text
        items.append(row)

    # ✅ 결과를 반환한다
    return result_code, result_msg, total_count, items

# ---------------------------------------------
# 5) 핵심 함수: (시군구코드, YYYYMM) 전건 수집
# ---------------------------------------------

def fetch_one(lawd_cd: str, deal_ymd: str, sleep_sec: float = 0.2):
    # ✅ 요청 결과 item들을 누적할 리스트를 만든다
    all_items = []

    # ✅ 첫 페이지부터 시작한다
    page_no = 1

    # ✅ 한 페이지에 최대한 많이 받는다 (보통 1000이 안전)
    num_rows = 1000

    # ✅ totalCount는 첫 응답에서 읽는다
    total_count = None

    # ✅ 페이지를 반복하면서 수집한다
    while True:
        # ✅ 요청 파라미터를 만든다
        params = {
            "serviceKey": SERVICE_KEY,
            "LAWD_CD": lawd_cd,
            "DEAL_YMD": deal_ymd,
            "pageNo": page_no,
            "numOfRows": num_rows,
        }

        # ✅ API 호출을 수행한다
        resp = requests.get(TRADE_URL, params=params, timeout=30)

        # ✅ HTTP 상태코드가 200이 아니면 실패 처리한다
        if resp.status_code != 200:
            return False, f"http_{resp.status_code}", 0, []

        # ✅ XML 파싱한다
        result_code, result_msg, tc, items = parse_xml(resp.text)

        # ✅ resultCode가 OK가 아니면 실패 처리한다
        if result_code != "000":
            return False, f"{result_code}_{result_msg}", 0, []

        # ✅ 첫 페이지에서 totalCount를 설정한다
        if total_count is None:
            total_count = tc

        # ✅ 이번 페이지 item들을 누적한다
        all_items.extend(items)

        # ✅ 더 이상 item이 없으면 반복 종료한다
        if len(items) == 0:
            break

        # ✅ 다음 페이지로 이동한다
        page_no += 1

        # ✅ 호출 제한 방지를 위해 잠깐 쉰다
        time.sleep(sleep_sec)

        # ✅ 안전장치: totalCount가 0이면 바로 종료한다
        if total_count == 0:
            break

        # ✅ 안전장치: 이미 totalCount만큼 모였으면 종료한다
        if len(all_items) >= total_count:
            break

    # ✅ 성공 리턴
    return True, "OK", total_count if total_count is not None else 0, all_items

# ---------------------------------------------
# 6) 메인: region_list × MONTHS 전수 수집
# ---------------------------------------------

# ✅ 시군구 코드 리스트를 읽는다
regions = pd.read_csv(REGION_LIST_PATH, dtype={"sigungu_code": str})

# ✅ 로그를 누적할 리스트를 만든다
log_rows = []

# ✅ 전체 반복(진행률 표시)
for deal_ymd in tqdm(MONTHS, desc="매매 수집(YYYYMM)"):
    # ✅ 월 폴더를 만든다
    month_dir = RAW_DIR / deal_ymd
    month_dir.mkdir(parents=True, exist_ok=True)

    # ✅ 월별로 지역 반복
    for _, r in regions.iterrows():
        # ✅ 시군구 코드를 가져온다
        lawd_cd = r["sigungu_code"]

        # ✅ 저장 파일 경로를 만든다 (지역×월 단위)
        out_path = month_dir / f"{lawd_cd}.json"

        # ✅ 이미 파일이 있으면 스킵(재시작/중복 방지)
        if out_path.exists():
            continue

        # ✅ 1건 수집
        ok, msg, total_count, items = fetch_one(lawd_cd=lawd_cd, deal_ymd=deal_ymd)

        # ✅ 결과를 파일로 저장한다(성공/실패 모두 기록)
        payload = {
            "lawd_cd": lawd_cd,
            "deal_ymd": deal_ymd,
            "ok": ok,
            "msg": msg,
            "total_count": total_count,
            "items": items,
        }

        # ✅ json 저장(utf-8)
        out_path.write_text(str(payload), encoding="utf-8")

        # ✅ 로그 행 추가
        log_rows.append({
            "type": "sale",
            "lawd_cd": lawd_cd,
            "deal_ymd": deal_ymd,
            "ok": ok,
            "msg": msg,
            "total_count": total_count,
            "saved_path": str(out_path),
        })

# ✅ 로그를 CSV로 저장한다
pd.DataFrame(log_rows).to_csv(LOG_PATH, index=False, encoding="utf-8-sig")

print(f"[완료] 매매 수집 로그 저장: {LOG_PATH}")
