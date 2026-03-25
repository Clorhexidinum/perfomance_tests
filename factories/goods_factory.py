"""Faker-based generators for goods Kafka payload."""

from __future__ import annotations

from datetime import date

from faker import Faker

from contracts.goods import GoodsItem, GoodsMessage, UomData

_faker: Faker = Faker("ru_RU")

_ITEM_TYPE_CODES: tuple[str, ...] = ("1HAW", "ROH", "FERT", "HALB")
_COUNTRY_ORI_ISO_CODES: tuple[str, ...] = ("FR", "DE", "IT", "ES", "NL", "PL", "GB")
_PUR_GROUPS: tuple[str, ...] = ("P04", "P01", "P05", "P10")
_ALT_UOMS: tuple[str, ...] = ("ST", "KAR", "PAL")
_ALT_UOM_ISO: dict[str, str] = {"ST": "PCE", "KAR": "CT", "PAL": "PAL"}


def generate_item_code() -> str:
    """Generate zero-padded 18-digit item code."""

    value: int = _faker.random_int(min=0, max=999_999_999_999_999_999)
    return f"{value:018d}"


def _generate_uom_data_for_alt(item_code: str, alt_uom: str) -> UomData:
    alt_uom_iso: str = _ALT_UOM_ISO[alt_uom]

    if alt_uom == "ST":
        numerator: int = 1
        denominator: int = 1
        length: float = 8
        width: float = 8
        height: float = 35
        unit_dim: str = "CM"
        unit_dim_iso: str = "CMT"
        volume: float = 2.24
        volume_unit: str = "CDM"
        volume_unit_iso: str = "DMQ"
        gross_wt: float = 2.5
    elif alt_uom == "KAR":
        numerator = 10
        denominator = 1
        length = 0
        width = 0
        height = 0
        unit_dim = ""
        unit_dim_iso = ""
        volume = 0
        volume_unit = ""
        volume_unit_iso = ""
        gross_wt = 0
    else:
        numerator = 100
        denominator = 1
        length = float(_faker.random_int(min=60, max=120))
        width = float(_faker.random_int(min=40, max=90))
        height = float(_faker.random_int(min=80, max=180))
        unit_dim = "CM"
        unit_dim_iso = "CMT"
        volume = (length * width * height) / 1_000.0
        volume_unit = "CDM"
        volume_unit_iso = "DMQ"
        gross_wt = float(_faker.random_int(min=10, max=50))

    return UomData(
        ITEM_CODE=item_code,
        ALT_UOM=alt_uom,
        ALT_UOM_ISO=alt_uom_iso,
        NUMERATOR=numerator,
        DENUMERATOR=denominator,
        LENGTH=length,
        WIDTH=width,
        HEIGHT=height,
        UNIT_DIM=unit_dim,
        UNIT_DIM_ISO=unit_dim_iso,
        VOLUME=volume,
        VOLUMEUNIT=volume_unit,
        VOLUMEUNIT_ISO=volume_unit_iso,
        GROSS_WT=gross_wt,
        UNIT_OF_WT="KG",
        UNIT_OF_WT_ISO="KGM",
        DELETE_SW="",
    )


def generate_uom_data(item_code: str) -> UomData:
    """Generate a random unit-of-measure record for an item."""

    alt_uom: str = _faker.random_element(_ALT_UOMS)
    return _generate_uom_data_for_alt(item_code=item_code, alt_uom=alt_uom)


def _generate_yyyymmdd() -> str:
    generated: date = _faker.date_between(start_date=date(2010, 1, 1), end_date=date(2030, 12, 31))
    return generated.strftime("%Y%m%d")


def _trim_sentence(text: str) -> str:
    return text[:-1] if text.endswith(".") else text


def generate_goods_item() -> GoodsItem:
    """Generate one goods item record."""

    item_code: str = generate_item_code()
    create_date: str = _generate_yyyymmdd()
    uom_count: int = _faker.random_int(min=1, max=3)

    alt_uoms: list[str] = ["ST"]
    remaining_alts: list[str] = [alt for alt in _ALT_UOMS if alt != "ST"]
    while len(alt_uoms) < uom_count:
        alt_uoms.append(_faker.random_element(remaining_alts))

    uom_data: list[UomData] = [_generate_uom_data_for_alt(item_code=item_code, alt_uom=alt) for alt in alt_uoms]
    long_desc: str = _trim_sentence(_faker.sentence(nb_words=9))
    short_desc: str = _trim_sentence(_faker.sentence(nb_words=5))

    return GoodsItem(
        ITEM_CODE=item_code,
        ITEM_TYPE_CODE=_faker.random_element(_ITEM_TYPE_CODES),
        SUB_CAT_CODE=f"{_faker.random_int(min=0, max=999999):06d}",
        ARTICLE_CAT_CODE=f"{_faker.random_int(min=0, max=99):02d}",
        REF_ITEM="",
        BASE_UOM_ISO="ST",
        BASE_UOM_EN="PCE",
        PO_UNIT_ISO="",
        PO_UNIT_EN="",
        MINREMLIFE=0,
        SHELF_LIFE=0,
        CREATE_DATE=create_date,
        DELN_DATE="99991231",
        BRAND_CODE=str(_faker.random_int(min=1, max=999)),
        LONG_DESC=long_desc,
        SHORT_DESC=short_desc,
        PUR_GROUP=_faker.random_element(_PUR_GROUPS),
        COUNTRYORI_ISO=_faker.random_element(_COUNTRY_ORI_ISO_CODES),
        PRICE_LEVEL_CODE="",
        LT_DUR=None,
        SITE_DATA=[],
        UOM_DATA=uom_data,
    )


def generate_goods_message(count: int = 1) -> GoodsMessage:
    """Generate the top-level goods message with `count` items."""

    items: list[GoodsItem] = [generate_goods_item() for _ in range(count)]
    return GoodsMessage(data=items)
