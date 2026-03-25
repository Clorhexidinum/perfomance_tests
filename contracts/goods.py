"""Pydantic models for goods Kafka payload."""

from typing import Any

from pydantic import BaseModel


class UomData(BaseModel):
    """Unit-of-measure record inside goods payload."""

    ITEM_CODE: str
    ALT_UOM: str
    ALT_UOM_ISO: str
    NUMERATOR: int
    DENUMERATOR: int
    LENGTH: float
    WIDTH: float
    HEIGHT: float
    UNIT_DIM: str
    UNIT_DIM_ISO: str
    VOLUME: float
    VOLUMEUNIT: str
    VOLUMEUNIT_ISO: str
    GROSS_WT: float
    UNIT_OF_WT: str
    UNIT_OF_WT_ISO: str
    DELETE_SW: str


class GoodsItem(BaseModel):
    """One goods item record inside goods payload."""

    ITEM_CODE: str
    ITEM_TYPE_CODE: str
    SUB_CAT_CODE: str
    ARTICLE_CAT_CODE: str
    REF_ITEM: str
    BASE_UOM_ISO: str
    BASE_UOM_EN: str
    PO_UNIT_ISO: str
    PO_UNIT_EN: str
    MINREMLIFE: int
    SHELF_LIFE: int
    CREATE_DATE: str
    DELN_DATE: str
    BRAND_CODE: str
    LONG_DESC: str
    SHORT_DESC: str
    PUR_GROUP: str
    COUNTRYORI_ISO: str
    PRICE_LEVEL_CODE: str
    LT_DUR: int | None
    SITE_DATA: list[Any]
    UOM_DATA: list[UomData]


class GoodsMessage(BaseModel):
    """Top-level Kafka message envelope."""

    data: list[GoodsItem]
    type: str = "JSON"
