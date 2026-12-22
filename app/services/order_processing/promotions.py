from dataclasses import dataclass


@dataclass(frozen=True)
class PromotionConfig:
    minimum_headcount: int
    reward: str


CFK_PROMOTION = PromotionConfig(
    minimum_headcount=30,
    reward="Complimentary dessert platter",
)


def get_eligible_promotion(
    headcount: int,
    promotion: PromotionConfig = CFK_PROMOTION,
) -> PromotionConfig | None:
    if isinstance(headcount, bool) or not isinstance(headcount, int):
        raise ValueError("Headcount must be a whole number.")

    if headcount <= 0:
        raise ValueError("Headcount must be greater than zero.")

    if headcount >= promotion.minimum_headcount:
        return promotion

    return None
