import pytest

from jun_wifi_lab.core.classification import (
    classify_overlap,
)


def make_ap(channel, width=20, band="2.4 GHz",
            offset=None):

    return {
        "channel": channel,
        "width_mhz": width,
        "band": band,
        "secondary_offset": offset,
    }


@pytest.mark.parametrize(
    "target, interferer, expected",
    [
        (
            make_ap(1),
            make_ap(1),
            "co_primary",
        ),
        (
            make_ap(1),
            make_ap(3),
            "partial_overlap",
        ),
        (
            make_ap(6),
            make_ap(3),
            "partial_overlap",
        ),
        (
            make_ap(6),
            make_ap(9),
            "partial_overlap",
        ),
        (
            make_ap(1),
            make_ap(6),
            "no_overlap",
        ),
        (
            make_ap(7),
            make_ap(3, 40, offset=1),
            "full_overlap",
        ),
        (
            make_ap(11),
            make_ap(11, 40, offset=-1),
            "co_primary",
        ),
        (
            make_ap(1),
            make_ap(3, 40, offset=1),
            "partial_overlap",
        ),
        (
            make_ap(11),
            make_ap(11, 40),
            "unsupported",
        ),
        (
            make_ap(1),
            make_ap(36, 80, "5 GHz"),
            "no_overlap",
        ),
        (
            make_ap(36, 80, "5 GHz"),
            make_ap(44, 80, "5 GHz"),
            "full_overlap",
        ),
        (
            make_ap(36, 80, "5 GHz"),
            make_ap(52, 80, "5 GHz"),
            "no_overlap",
        ),
    ],
)
def test_classify_overlap(
    target, interferer, expected
):
    assert classify_overlap(
        target, interferer
    ) == expected
