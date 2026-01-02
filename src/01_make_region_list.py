import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ✅ 폴더 안의 파일명을 정확히 적어라(확장자 포함!)
INPUT_PATH = PROJECT_ROOT / "data" / "region_codes.csv" / "국토교통부_법정동코드_20250805.csv"

OUTPUT_PATH = PROJECT_ROOT / "data" / "processed" / "region_list.csv"
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

if not INPUT_PATH.exists():
    raise FileNotFoundError(f"입력 파일이 없습니다: {INPUT_PATH}\n")

# ✅ CSV 읽기 (cp949 우선)
try:
    df = pd.read_csv(INPUT_PATH, encoding="cp949")
except UnicodeDecodeError:
    df = pd.read_csv(INPUT_PATH, encoding="utf-8")

# ✅ 컬럼명 정리 (BOM/공백 제거)
df.columns = df.columns.astype(str).str.replace("\ufeff", "", regex=False).str.strip()

# ✅ 컬럼이 1개로 읽히면 탭 구분자로 다시 읽기
if len(df.columns) == 1:
    try:
        df = pd.read_csv(INPUT_PATH, encoding="cp949", sep="\t")
    except UnicodeDecodeError:
        df = pd.read_csv(INPUT_PATH, encoding="utf-8", sep="\t")
    df.columns = df.columns.astype(str).str.replace("\ufeff", "", regex=False).str.strip()

print("[DEBUG] columns =", list(df.columns))

CODE_COL = "법정동코드"
NAME_COL = "법정동명"
STATUS_COL = "폐지여부"

for col in [CODE_COL, NAME_COL, STATUS_COL]:
    if col not in df.columns:
        raise ValueError(f"필수 컬럼이 없습니다: {col}\n현재 컬럼: {list(df.columns)}")

# ✅ '존재'만 남김
df_active = df[df[STATUS_COL].astype(str).str.strip() == "존재"].copy()

# ✅ 서울/경기/인천만
target_prefix = ("서울특별시", "경기도", "인천광역시")
name_str = df_active[NAME_COL].astype(str).str.strip()
df_active = df_active[name_str.str.startswith(target_prefix)].copy()

# ✅ 시군구 코드(앞 5자리)
df_active["code_str"] = df_active[CODE_COL].astype(str).str.strip()
df_active["sigungu_code"] = df_active["code_str"].str[:5]

# ✅ 시도/시군구명 추출
tokens = df_active[NAME_COL].astype(str).str.strip().str.split()
df_active["sido_name"] = tokens.str[0]
df_active["sigungu_name"] = tokens.str[1]

third = tokens.str[2]

is_gyeonggi = df_active["sido_name"] == "경기도"
is_lower_gu = third.notna() & third.astype(str).str.endswith("구")

# 경기도의 '시 + 구' 케이스 제외
df_active = df_active[~(is_gyeonggi & is_lower_gu)].copy()
df_active = df_active.dropna(subset=["sigungu_name"]).copy()

out = df_active.drop_duplicates(subset=["sigungu_code"])[
    ["sigungu_code", "sido_name", "sigungu_name"]
].copy()

out = out.sort_values(["sido_name", "sigungu_code"]).reset_index(drop=True)
out.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")

print(f"[완료] 저장 경로: {OUTPUT_PATH}")
print(f"[개수] 총 {len(out)}개")
print(out.head(10))
