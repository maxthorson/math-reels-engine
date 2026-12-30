from pydantic import BaseModel, ConfigDict, Field, model_validator


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    language: str = "en-US"
    width: int = 1080
    height: int = 1920
    fps: int = 30
    preview_width: int = 540
    preview_height: int = 960
    duration_min_s: int = 15
    duration_max_s: int = 60
    stage_attempts: int = Field(default=3, ge=1, le=3)
    model_calls_per_reel: int = Field(default=12, ge=0, le=12)
    model_input_tokens: int = Field(default=8192, ge=1, le=8192)
    model_output_tokens: int = Field(default=2048, ge=1, le=2048)
    symbolic_check_s: float = Field(default=10.0, gt=0, le=10)
    reel_wall_s: int = Field(default=1800, ge=1, le=1800)
    work_quota_bytes: int = Field(default=5 * 1024**3, ge=1, le=5 * 1024**3)
    min_free_bytes: int = Field(default=30 * 1024**3, ge=0)
    worker_soft_gib: int = Field(default=24, ge=1, le=24)
    worker_hard_gib: int = Field(default=30, ge=1, le=30)
    generation_api_usd: int = Field(default=0, ge=0, le=0)
    active_jobs: int = Field(default=1, ge=1, le=1)
    batch_limit: int = Field(default=20, ge=1, le=20)

    @model_validator(mode="after")
    def coherent(self):
        if self.language != "en-US" or self.fps != 30:
            raise ValueError("Only en-US at 30 fps is currently supported")
        if self.duration_min_s < 15 or self.duration_max_s > 60 or self.duration_min_s > self.duration_max_s:
            raise ValueError("Duration range must be within 15–60 seconds")
        if self.worker_soft_gib > self.worker_hard_gib:
            raise ValueError("Soft memory budget must not exceed hard budget")
        return self
