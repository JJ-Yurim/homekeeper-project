import argparse
from datetime import date
from html import escape
from pathlib import Path

from homekeeper import ROOT, DistrictResult, summarize


def percentage(value: float | None) -> str:
    return f"{value:.1%}" if value is not None else "집계 자료 부족"


def build_tile(row: DistrictResult) -> str:
    score = row.demo_score
    score_text = f"{score:.1f}" if score is not None else "집계 자료 부족"
    band = "missing" if score is None else "high" if score >= 65 else "mid" if score >= 45 else "low"
    return f'''
      <details class="tile {band}" style="--column:{row.grid_x};--row:{row.grid_y}">
        <summary>
          <span class="district">{escape(row.district)}</span>
          <span>{escape(row.dong)}</span>
          <strong>{score_text}</strong>
        </summary>
        <dl>
          <dt>신축빌라 비율</dt><dd>{percentage(row.new_villa_ratio)}</dd>
          <dt>전세가율 대리지표</dt><dd>{percentage(row.lease_to_sale_ratio)}</dd>
          <dt>매매·전세 표본 수</dt><dd>{row.sale_count}건 · {row.lease_count}건</dd>
        </dl>
      </details>'''


def render_map(rows: list[DistrictResult]) -> str:
    tiles = "\n".join(build_tile(row) for row in rows)
    return f'''<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>HomeKeeper · 합성 지역 지도</title>
  <style>
    :root {{ color-scheme: light; font: 16px/1.55 "Malgun Gothic", system-ui, sans-serif; }}
    body {{ margin: 0; background: #f5f4ee; color: #18332b; }}
    main {{ max-width: 860px; margin: auto; padding: clamp(20px, 5vw, 56px); }}
    h1 {{ margin: 0 0 12px; font-size: clamp(32px, 6vw, 56px); line-height: 1.12; }}
    h2 {{ font-size: 1.15rem; margin: 0 0 12px; }}
    p {{ margin: 0 0 24px; }}
    .legend {{ display: flex; gap: 8px 14px; flex-wrap: wrap; padding: 0; margin: 0 0 18px; }}
    .legend li {{ list-style: none; padding: 4px 9px; border-radius: 6px; }}
    .map {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }}
    .tile {{ grid-column: var(--column); grid-row: var(--row); border-radius: 12px; }}
    .low {{ background: #d6eddd; }}
    .mid {{ background: #efe1a7; }}
    .high {{ background: #ecc8b6; }}
    .missing {{ background: #e3e5e1; }}
    summary {{ padding: 14px; cursor: pointer; }}
    summary span {{ display: block; }}
    summary strong {{ display: block; font-size: 1.55rem; }}
    .district {{ font-size: .86rem; }}
    dl {{ margin: 0; padding: 0 14px 14px; font-size: .85rem; }}
    dd {{ margin: 0 0 8px; font-weight: bold; }}
    @media (max-width: 560px) {{
      .map {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .tile {{ grid-column: auto; grid-row: auto; }}
    }}
  </style>
</head>
<body>
  <main>
    <h1>HomeKeeper</h1>
    <p>가상 지역과 합성 데이터로 만든 지도 데모입니다. 점수는 집계와 시각화 확인용입니다.</p>
    <h2>지역별 예시 점수</h2>
    <ul class="legend" aria-label="점수 범례">
      <li class="low">45 미만</li><li class="mid">45 이상 65 미만</li>
      <li class="high">65 이상</li><li class="missing">자료 부족</li>
    </ul>
    <section class="map" aria-label="예시 지역 지도">
{tiles}
    </section>
  </main>
</body>
</html>
'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Render the HomeKeeper synthetic map")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs" / "map.html")
    args = parser.parse_args()
    rows, _ = summarize(ROOT / "data", date(2020, 1, 1))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(render_map(rows).encode("utf-8"))
    print(args.output)
