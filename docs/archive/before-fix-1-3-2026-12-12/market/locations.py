"""Mongolian administrative divisions used for delivery addresses and delivery zones.

Ulaanbaatar is the one city with districts (дүүрэг) and khoroo; the 21 aimags have sums (сум) and bags (баг).
Two delivery zones follow from it: a parcel inside Ulaanbaatar travels with a local courier, a parcel to an aimag
travels with a bus or cargo company, so shops price them separately and many only serve the city.
"""
from __future__ import annotations

CAPITAL = 'Улаанбаатар'

AIMAGS = [
    'Архангай', 'Баян-Өлгий', 'Баянхонгор', 'Булган', 'Говь-Алтай', 'Говьсүмбэр', 'Дархан-Уул', 'Дорноговь', 'Дорнод',
    'Дундговь', 'Завхан', 'Орхон', 'Өвөрхангай', 'Өмнөговь', 'Сүхбаатар', 'Сэлэнгэ', 'Төв', 'Увс', 'Ховд', 'Хөвсгөл', 'Хэнтий',
]
UB_DISTRICTS = ['Багануур', 'Багахангай', 'Баянгол', 'Баянзүрх', 'Налайх', 'Сонгинохайрхан', 'Сүхбаатар', 'Хан-Уул', 'Чингэлтэй']
REGIONS = [CAPITAL, *AIMAGS]

ZONE_CITY = 'city'
ZONE_COUNTRY = 'countryside'
ZONE_LABELS = {ZONE_CITY: 'Хотын дотор', ZONE_COUNTRY: 'Орон нутаг'}


def zone_of(region: str) -> str:
    """Ulaanbaatar is the city zone; every aimag is the countryside zone."""
    return ZONE_CITY if (region or '').strip() == CAPITAL else ZONE_COUNTRY


def is_region(value: str) -> bool:
    return (value or '').strip() in REGIONS


def compose_address(region: str, district: str, khoroo: str, details: str) -> str:
    """One readable line for the courier: aimag/city, district/sum, khoroo/bag, then the house or landmark."""
    return ', '.join(p.strip() for p in (region, district, khoroo, details) if p and p.strip())
