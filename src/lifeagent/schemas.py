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


WorkoutKind = Literal["有氧", "力量", "其他"]


class Workout(Strict):
    day: date
    kind: WorkoutKind
    minutes: int = Field(strict=True, ge=1, le=1440)
    notes: str | None = Field(default=None, max_length=1000)


class NewWorkout(Workout):
    entry_id: str | None = Field(default=None, min_length=1, max_length=36)


class WorkoutReview(Strict):
    observation: Literal["以有氧为主", "以力量为主", "包含多类训练", "有训练记录"]
    action: Literal["保持短记录习惯", "按精力安排下次训练", "为休息留出时间"]

    @model_validator(mode="after")
    def check_evidence(self, info):
        facts = info.context
        if not facts or not facts["session_count"]:
            raise ValueError("Missing training facts")
        kinds = facts["by_kind"]
        if self.observation == "包含多类训练":
            if sum(v["count"] > 0 for v in kinds.values()) < 2:
                raise ValueError("Expected multiple kinds")
        elif self.observation != "有训练记录":
            kind = {"以有氧为主": "有氧", "以力量为主": "力量"}[self.observation]
            if kinds[kind]["minutes"] * 2 <= facts["total_minutes"]:
                raise ValueError("No majority by duration")
        return self
