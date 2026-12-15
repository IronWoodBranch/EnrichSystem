from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Category = Literal[
    "睡眠",
    "技术学习",
    "语言学习",
    "阅读",
    "运动",
    "吉他",
    "工作",
    "娱乐",
    "生活",
    "状态",
]


class Input(Strict):
    text: str = Field(min_length=1, max_length=5000)
    day: date


class Activity(Strict):
    category: Category
    description: str = Field(min_length=1, max_length=1000)
    minutes: int | None = Field(ge=0, le=1440, strict=True)


class Extraction(Strict):
    items: list[Activity] = Field(min_length=1, max_length=30)


class Revision(Extraction):
    day: date
    version: int


class Goal(Strict):
    category: Category
    target: int = Field(gt=0, le=10080, strict=True)


class Advice(Strict):
    focus: Category
    constraint: Literal["工作安排", "睡眠与休息", "身体状态", "信息不足"]
    action: Literal["拆成小步骤", "预留休息时间", "安排固定时段", "补充记录"]

    @model_validator(mode="after")
    def check_focus(self, info):
        if info.context and self.focus not in info.context["totals"]:
            raise ValueError("unsupported focus")
        return self
