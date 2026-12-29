"""GardenLab Fertiliser Calculator - NPK targets to real product grams."""
from dataclasses import dataclass

@dataclass
class Product:
    name: str
    n: float; p: float; k: float   # % by weight
    organic: bool

PRODUCTS = [
    Product("Urea", 46, 0, 0, False),
    Product("DAP", 18, 46, 0, False),
    Product("MOP (potash)", 0, 0, 60, False),
    Product("NPK 19-19-19", 19, 19, 19, False),
    Product("Neem cake", 5, 1, 1.5, True),
    Product("Bone meal", 3, 15, 0, True),
    Product("Wood ash", 0, 1, 5, True),
    Product("Composted manure", 1.5, 1, 1.5, True),
]
# Recommended nutrient grams per m2 per season: (N, P2O5, K2O)
CROP_NEEDS = {
    "tomato": (12, 8, 16), "cabbage": (14, 6, 12), "carrot": (6, 6, 10),
    "lettuce": (8, 4, 8), "beans": (4, 6, 8), "potato": (10, 8, 18),
    "chilli": (10, 6, 12), "onion": (9, 6, 10),
}

def product_grams(nutrient_g: float, percent: float) -> float:
    if percent <= 0:
        raise ValueError("product contains none of this nutrient")
    return round(nutrient_g / (percent / 100), 1)

def plan(crop: str, area_m2: float, organic_only: bool = False) -> dict:
    """Pick one product per nutrient and compute grams for the bed."""
    n_need, p_need, k_need = (x * area_m2 for x in CROP_NEEDS[crop])
    pool = [p for p in PRODUCTS if p.organic or not organic_only]
    def best(attr):
        return max(pool, key=lambda p: getattr(p, attr))
    result = {}
    for label, need, attr in [("N", n_need, "n"), ("P", p_need, "p"), ("K", k_need, "k")]:
        prod = best(attr)
        result[label] = (prod.name, product_grams(need, getattr(prod, attr)))
    result["needs_g"] = (round(n_need, 1), round(p_need, 1), round(k_need, 1))
    return result

def split_schedule(total_g: float, splits: int) -> list[float]:
    """Nitrogen is split to avoid leaching; equal doses per split."""
    if splits <= 0:
        raise ValueError("splits must be positive")
    each = round(total_g / splits, 1)
    doses = [each] * splits
    doses[-1] = round(total_g - each * (splits - 1), 1)
    return doses

def warnings(crop: str, applied_n_g_per_m2: float) -> list[str]:
    out = []
    recommended = CROP_NEEDS[crop][0]
    if applied_n_g_per_m2 > recommended * 1.5:
        out.append("Excess nitrogen: lush leaves, poor fruiting, pest attraction")
    if crop == "beans" and applied_n_g_per_m2 > 6:
        out.append("Legumes fix their own N - extra N suppresses nodulation")
    if crop == "carrot" and applied_n_g_per_m2 > 9:
        out.append("Excess N forks carrot roots")
    return out or ["Within recommended range"]

def cost_estimate(plan_result: dict, price_per_kg: dict) -> float:
    """Estimate fertiliser cost from a plan() result and prices/kg."""
    total = 0.0
    for label in ("N", "P", "K"):
        name, grams = plan_result[label]
        total += grams / 1000 * price_per_kg.get(name, 0)
    return round(total, 2)

def organic_matter_credit(compost_kg_per_m2: float) -> tuple:
    """Approx N-P-K grams/m2 supplied by compost (slow release)."""
    # compost ~1.5% N, 1% P, 1.5% K, about 30% available year one
    avail = 0.30
    kg = compost_kg_per_m2
    return (round(kg * 15 * avail, 1), round(kg * 10 * avail, 1),
            round(kg * 15 * avail, 1))

def main() -> None:
    for crop, area, organic in [("tomato", 4, False), ("carrot", 3, True), ("beans", 5, False)]:
        p = plan(crop, area, organic)
        print(f"\n{crop.title()} bed {area} m2 ({'organic' if organic else 'standard'})")
        print(f"  Nutrient need N-P-K: {p['needs_g']} g")
        for label in ("N", "P", "K"):
            name, grams = p[label]
            print(f"  {label}: {grams:7.1f} g of {name}")
        n_grams = p["N"][1]
        print(f"  Apply N in 3 splits: {split_schedule(n_grams, 3)} g")
        for w in warnings(crop, p["needs_g"][0] / area):
            print(f"  check: {w}")

if __name__ == "__main__":
    main()
