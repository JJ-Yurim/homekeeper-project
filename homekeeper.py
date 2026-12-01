import argparse
import csv
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parent
VILLA_USES = {"연립주택", "다세대주택"}
OFFICETEL_USES = {"오피스텔"}
RESIDENTIAL_USES = VILLA_USES | OFFICETEL_USES | {"아파트", "단독주택"}


@dataclass
class BuildingCounts:
    residential_buildings: int = 0
    residential_households: int = 0
    villa_households: int = 0
    new_villa_households: int = 0
    officetel_households: int = 0
    new_officetel_households: int = 0

    def add(self, use: str, households: int, is_new: bool) -> None:
        if use not in RESIDENTIAL_USES:
            return
        self.residential_buildings += 1
        self.residential_households += households
        if use in VILLA_USES:
            self.villa_households += households
            if is_new:
                self.new_villa_households += households
        if use in OFFICETEL_USES:
            self.officetel_households += households
            if is_new:
                self.new_officetel_households += households


@dataclass(frozen=True)
class DistrictResult:
    region_code: str
    district: str
    dong: str
    grid_x: int
    grid_y: int
    residential_buildings: int
    residential_households: int
    villa_households: int
    new_villa_households: int
    officetel_households: int
    new_officetel_households: int
    new_villa_ratio: float
    new_officetel_ratio: float
    sale_count: int
    lease_count: int
    sale_median: float | None
    deposit_median: float | None
    lease_to_sale_ratio: float | None
    demo_score: float | None


def read_rows(path: Path, fields: set[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        missing = fields - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path.name}: missing columns {', '.join(sorted(missing))}")
        rows = list(reader)
    if any(None in row or any(row[field] is None for field in fields) for row in rows):
        raise ValueError(f"{path.name}: malformed row")
    return rows


def district_key(district: str, dong: str) -> tuple[str, str]:
    return "".join(district.split()), "".join(dong.split())


def summarize(input_dir: Path, new_since: date) -> tuple[list[DistrictResult], int]:
    districts = read_rows(
        input_dir / "districts.csv", {"region_code", "district", "dong", "grid_x", "grid_y"},
    )
    by_name = {district_key(row["district"], row["dong"]): row["region_code"] for row in districts}
    codes = {row["region_code"] for row in districts}
    if not districts or len(by_name) != len(districts) or len(codes) != len(districts):
        raise ValueError("districts.csv: expected unique district names and region codes")

    buildings = defaultdict(BuildingCounts)
    records = read_rows(
        input_dir / "buildings.csv", {"region_code", "building_use", "approval_date", "households"},
    )
    for row in records:
        code = row["region_code"]
        households = int(row["households"])
        if code not in codes or households < 0:
            raise ValueError("buildings.csv: unknown region code or negative household count")
        is_new = date.fromisoformat(row["approval_date"]) >= new_since
        buildings[code].add(row["building_use"], households, is_new)

    prices = defaultdict(list)
    unmatched = 0
    for row in read_rows(input_dir / "transactions.csv", {"district", "dong", "kind", "amount"}):
        kind = row["kind"]
        amount = int(row["amount"])
        if kind not in {"sale", "lease"} or amount <= 0:
            raise ValueError("transactions.csv: expected sale or lease with a positive amount")
        code = by_name.get(district_key(row["district"], row["dong"]))
        if code is None:
            unmatched += 1
            continue
        prices[code, kind].append(amount)

    results = []
    for row in districts:
        code = row["region_code"]
        counts = buildings[code]
        sales, leases = prices[code, "sale"], prices[code, "lease"]
        villa_share = counts.new_villa_households / counts.villa_households if counts.villa_households else 0.0
        office_share = (
            counts.new_officetel_households / counts.officetel_households
            if counts.officetel_households else 0.0
        )
        sale_price = median(sales) if sales else None
        deposit = median(leases) if leases else None
        ratio = round(deposit / sale_price, 4) if deposit is not None and sale_price is not None else None
        score = round(100 * (0.65 * min(ratio, 1.0) + 0.35 * villa_share), 1) if ratio is not None else None
        results.append(DistrictResult(
            code, row["district"], row["dong"], int(row["grid_x"]), int(row["grid_y"]),
            **asdict(counts),
            new_villa_ratio=round(villa_share, 4), new_officetel_ratio=round(office_share, 4),
            sale_count=len(sales), lease_count=len(leases),
            sale_median=sale_price, deposit_median=deposit, lease_to_sale_ratio=ratio, demo_score=score,
        ))
    return results, unmatched


def write_summary(results: list[DistrictResult], path: Path) -> None:
    rows = [asdict(result) for result in results]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="HomeKeeper synthetic district summary")
    parser.add_argument("--input-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--new-since", type=date.fromisoformat, default=date(2020, 1, 1))
    parser.add_argument("--output", type=Path, default=ROOT / "outputs" / "district-summary.csv")
    args = parser.parse_args()
    summary, unmatched_rows = summarize(args.input_dir, args.new_since)
    write_summary(summary, args.output)
    print(f"{len(summary)} districts, {unmatched_rows} unmatched transaction rows")
    print(args.output)
