"""Trading strategy spec — generic, industry-standard structure.

Subclass `Spec` with the fields a typical rule-based strategy walkthrough
exposes. Nothing here encodes a specific strategy; it's a container for whatever
the teacher in the video explicitly states.
"""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field

from tutorscribe.schema import Spec


class StrategyRule(BaseModel):
    """A single named rule with one or more conditions."""

    description: str
    conditions: list[str] = Field(default_factory=list)
    timeframe: Optional[str] = None


class StrategySpec(Spec):
    """Output schema for a trading-tutorial video."""

    timeframes: list[str] = Field(
        default_factory=list,
        description="Timeframes the strategy operates on, e.g. ['1H', '5m'].",
    )
    instruments: list[str] = Field(
        default_factory=list,
        description="Symbols / instruments mentioned, e.g. ['SPY', 'NQ'].",
    )
    market_regime: Optional[str] = Field(
        default=None,
        description="When this works: 'trending' | 'ranging' | 'any' | other label.",
    )
    indicators_required: list[str] = Field(
        default_factory=list,
        description="Indicators the teacher uses (e.g. 'EMA(20)', 'VWAP', 'ATR(14)').",
    )

    entry: list[StrategyRule] = Field(default_factory=list)
    exit: list[StrategyRule] = Field(default_factory=list)
    invalidation: list[StrategyRule] = Field(default_factory=list)

    risk_management: list[str] = Field(
        default_factory=list,
        description="Position sizing, stop placement, R-multiple targets, etc.",
    )
    external_factors: list[str] = Field(
        default_factory=list,
        description="Macro / news / liquidity conditions noted as filters.",
    )
    edge_cases: list[str] = Field(
        default_factory=list,
        description="Counter-examples or 'when not to take it' the teacher mentions.",
    )
