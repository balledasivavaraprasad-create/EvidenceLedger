from typing import Literal

from pydantic import Field

from app.models.common import StrictModel


class ExecutionConditionEnvelope(StrictModel):
    """Experimental conditions required to determine benchmark comparability."""

    model_name: str = Field(min_length=1)
    model_params_b: float | None = Field(default=None, gt=0.0)
    draft_model: str | None = None
    precision: Literal["BF16", "FP8", "INT4", "FP16", "INT8", "unspecified"] = "unspecified"
    hardware_sku: str | None = None
    gpu_count: int | None = Field(default=None, ge=1)
    interconnect: str | None = None
    isl: int | None = Field(default=None, ge=1)
    osl: int | None = Field(default=None, ge=1)
    batch_size: int | None = Field(default=None, ge=1)
    batch_policy: Literal["continuous", "static", "bs=1", "unspecified"] = "unspecified"
    kv_cache_precision: str | None = None
    warmup_iters: int | None = Field(default=None, ge=0)
    serving_engine: str | None = None
    engine_version: str | None = None
