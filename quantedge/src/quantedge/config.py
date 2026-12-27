from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class CostComponent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    rate_bps: float | None = Field(default=None, ge=0)
    flat_inr: float | None = Field(default=None, ge=0)
    minimum_inr: float | None = Field(default=None, ge=0)
    maximum_inr: float | None = Field(default=None, ge=0)
    source: str = Field(min_length=1)

    @field_validator("source")
    @classmethod
    def official_source_required(cls, value: str) -> str:
        if value.strip().lower().startswith("todo"):
            raise ValueError("source must point to an official or verified source")
        return value

    @model_validator(mode="after")
    def formula_is_complete(self) -> CostComponent:
        if (self.rate_bps is None) == (self.flat_inr is None):
            raise ValueError(
                "set exactly one of rate_bps or flat_inr for each cost component"
            )
        if (
            self.minimum_inr is not None
            and self.maximum_inr is not None
            and self.minimum_inr > self.maximum_inr
        ):
            raise ValueError("minimum_inr cannot exceed maximum_inr")
        return self


class GSTConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    rate: float = Field(gt=0, le=1)
    applies_to: list[str] = Field(min_length=1)
    source: str = Field(min_length=1)

    @field_validator("source")
    @classmethod
    def official_source_required(cls, value: str) -> str:
        if value.strip().lower().startswith("todo"):
            raise ValueError("source must point to an official or verified source")
        return value


class CostConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    as_of: date
    slippage_bps: float = Field(ge=0)
    buy: list[CostComponent] = Field(min_length=1)
    sell: list[CostComponent] = Field(min_length=1)
    gst: GSTConfig

    def _side_cost_inr(
        self,
        components: list[CostComponent],
        order_value_inr: float,
        order_count: int = 1,
    ) -> float:
        charges = 0.0
        gst_base = 0.0
        for component in components:
            if component.rate_bps is not None:
                charge = order_value_inr * component.rate_bps / 10_000.0
            else:
                charge = (component.flat_inr or 0.0) * order_count
            if component.minimum_inr is not None:
                charge = max(charge, component.minimum_inr)
            if component.maximum_inr is not None:
                charge = min(charge, component.maximum_inr)
            charges += charge
            if component.name in self.gst.applies_to:
                gst_base += charge
        return charges + gst_base * self.gst.rate

    def buy_cost_inr(self, order_value_inr: float, order_count: int = 1) -> float:
        return self._side_cost_inr(self.buy, order_value_inr, order_count)

    def sell_cost_inr(self, order_value_inr: float, order_count: int = 1) -> float:
        return self._side_cost_inr(self.sell, order_value_inr, order_count)


class UniverseItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ticker: str
    reason: str


class Universe(BaseModel):
    model_config = ConfigDict(extra="forbid")
    selection_date: date
    items: list[UniverseItem] = Field(min_length=10, max_length=30)


class Portfolio(BaseModel):
    model_config = ConfigDict(extra="forbid")
    top_k: int = Field(ge=1, le=10)
    rebalance: Literal["weekly", "monthly"]
    max_gross: float = Field(gt=0, le=1.0)


class DataWindow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start: date
    end: date
    validation_end: date
    benchmark_ticker: str

    @model_validator(mode="after")
    def ordered(self) -> DataWindow:
        if not (self.start < self.validation_end < self.end):
            raise ValueError("dates must satisfy start < validation_end < end")
        return self


class ExperimentConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    data: DataWindow
    portfolio: Portfolio
    seed: int = 42


def load_yaml(path: Path, model: type[BaseModel]) -> BaseModel:
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return model.model_validate(data)
