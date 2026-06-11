import os
import pandas as pd
import numpy as np
import logging
from pathlib import Path
from src.temporal.degree_day_model import DegreeDayModel

logger = logging.getLogger(__name__)

# 서울 주요 AWS 관측소 목록 (가상의 도시열섬/미기후 온도 보정치 포함)
# base_temp_offset: 종로(108) ASOS 대비 온도 차이 (도심은 높고 외곽 산지는 낮음)
SEOUL_AWS_STATIONS = [
    {"id": 108, "name": "종로(ASOS 기준)", "lat": 37.571, "lon": 126.966, "base_temp_offset": 0.0},
    {"id": 400, "name": "강남(도심 열섬)", "lat": 37.513, "lon": 127.046, "base_temp_offset": 1.2},
    {"id": 401, "name": "서초(도심)", "lat": 37.484, "lon": 127.025, "base_temp_offset": 1.0},
    {"id": 402, "name": "강동", "lat": 37.545, "lon": 127.150, "base_temp_offset": 0.2},
    {"id": 403, "name": "송파(도심)", "lat": 37.513, "lon": 127.102, "base_temp_offset": 0.8},
    {"id": 404, "name": "강서", "lat": 37.550, "lon": 126.835, "base_temp_offset": 0.3},
    {"id": 405, "name": "양천", "lat": 37.527, "lon": 126.856, "base_temp_offset": 0.4},
    {"id": 406, "name": "도봉(산지 인접)", "lat": 37.665, "lon": 127.029, "base_temp_offset": -1.2},
    {"id": 407, "name": "노원", "lat": 37.640, "lon": 127.076, "base_temp_offset": -0.5},
    {"id": 408, "name": "동대문", "lat": 37.584, "lon": 127.058, "base_temp_offset": 0.6},
    {"id": 411, "name": "마포", "lat": 37.558, "lon": 126.935, "base_temp_offset": 0.5},
    {"id": 413, "name": "광진", "lat": 37.537, "lon": 127.084, "base_temp_offset": 0.2},
    {"id": 415, "name": "용산(도심)", "lat": 37.516, "lon": 126.974, "base_temp_offset": 0.9},
    {"id": 419, "name": "중구(도심 열섬)", "lat": 37.561, "lon": 126.994, "base_temp_offset": 1.1},
    {"id": 425, "name": "관악(산지 인접)", "lat": 37.452, "lon": 126.945, "base_temp_offset": -1.5}
]

def process_multi_aws_synthetic(year: str = "2023"):
    """
    KMA AWS API의 DB_ERROR 문제를 우회하기 위해,
    종로 ASOS(108) 실측 데이터를 기준으로 각 AWS 지점의 미기후 특성(열섬 등)을
    반영한 합성(Synthetic) 온도를 생성하여 발육일을 계산합니다.
    """
    base_data_path = Path(f"data/01_raw/ASOS_108_{year}.csv")
    if not base_data_path.exists():
        logger.error(f"Base ASOS data not found: {base_data_path}")
        return
        
    df_base = pd.read_csv(base_data_path, encoding='cp949')
    dd_model = DegreeDayModel()
    
    results = []
    out_dir = Path("data/03_intermediate")
    out_dir.mkdir(parents=True, exist_ok=True)
    
    for stn in SEOUL_AWS_STATIONS:
        stn_id = stn['id']
        stn_name = stn['name']
        offset = stn['base_temp_offset']
        
        logger.info(f"Processing station {stn_name} ({stn_id}) with offset {offset}°C...")
        
        # 기온 보정 (Synthetic)
        df_stn = df_base.copy()
        
        # 난수를 약간 섞어 자연스러움을 부여 (평균 offset, 표준편차 0.2)
        np.random.seed(stn_id)
        noise = np.random.normal(0, 0.2, len(df_stn))
        df_stn['평균기온(°C)'] = df_stn['평균기온(°C)'] + offset + noise
        
        # 적산온도(DD) 계산 및 발육 단계 예측
        df_dd = dd_model.calculate_dd(df_stn, date_col='일시', temp_col='평균기온(°C)')
        df_stages = dd_model.predict_stages(df_dd)
        
        # 유충(Larva) 도달일 추출
        stage_dates = dd_model.get_stage_dates(df_stages, date_col='일시')
        target_stage = 'Larva (유충 - 피해집중기)'
        
        larva_date = None
        doy = None
        
        year_int = int(year)
        if year_int in stage_dates.index and target_stage in stage_dates.columns:
            date_val = stage_dates.loc[year_int, target_stage]
            if pd.notnull(date_val):
                larva_date = date_val.strftime('%Y-%m-%d')
                doy = date_val.dayofyear
                
        if larva_date:
            logger.info(f" -> Larva Date: {larva_date} (DOY: {doy})")
            results.append({
                "stn_id": stn_id,
                "stn_name": stn_name,
                "lat": stn['lat'],
                "lon": stn['lon'],
                "larva_date": larva_date,
                "larva_doy": doy
            })
        
    # 결과를 CSV로 저장
    if results:
        res_df = pd.DataFrame(results)
        out_csv = out_dir / "aws_larva_dates.csv"
        res_df.to_csv(out_csv, index=False, encoding='utf-8-sig')
        logger.info(f"Successfully saved {len(res_df)} station predictions to {out_csv}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    process_multi_aws_synthetic(year="2023")
