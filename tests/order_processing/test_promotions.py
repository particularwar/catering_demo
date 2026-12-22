
import pytest

from app.services.order_processing.promotions import (
    CFK_PROMOTION,
    PromotionConfig,
    get_eligible_promotion,
)


def test_cfk_promotion_configuration():
    assert CFK_PROMOTION.minimum_headcount == 30
    assert CFK_PROMOTION.reward == "Complimentary dessert platter"


@pytest.mark.parametrize("headcount", [30, 31, 50, 100])
def test_promotion_is_eligible(headcount):
    result = get_eligible_promotion(headcount)

    assert result == CFK_PROMOTION


@pytest.mark.parametrize("headcount", [1, 10, 29])
def test_promotion_is_not_eligible(headcount):
    assert get_eligible_promotion(headcount) is None


def test_custom_promotion_configuration():
    custom_promotion = PromotionConfig(
        minimum_headcount=20,
        reward="Complimentary drinks",
    )

    result = get_eligible_promotion(
        headcount=20,
        promotion=custom_promotion,
    )

    assert result == custom_promotion


@pytest.mark.parametrize("headcount", [0, -1, -10])
def test_invalid_headcount_is_rejected(headcount):
    with pytest.raises(ValueError):
        get_eligible_promotion(headcount)


@pytest.mark.parametrize("headcount", [1.5, "30", True])
def test_non_integer_headcount_is_rejected(headcount):
    with pytest.raises(ValueError):
        get_eligible_promotion(headcount)
