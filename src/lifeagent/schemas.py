from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


Category = Literal[
    "睡眠",
    "技术学习",
    "编程",
    "LeetCode",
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


Page = Annotated[int, Field(strict=True, ge=0, le=2147483647)]
Minutes = Annotated[int, Field(strict=True, ge=0, le=1440)]
Title = Annotated[str, Field(min_length=1, max_length=300)]
Total = Annotated[int, Field(strict=True, gt=0, le=2147483647)]


class BookCreate(Strict):
    title: Title
    total_pages: Total | None = None
    current_page: Page = 0
    notes: str = Field(default="", max_length=5000)
    started_on: date | None = None
    completed: bool | None = None
    finished_on: date | None = None


class BookEdit(Strict):
    title: Title | None = None
    total_pages: Total | None = None
    notes: str | None = Field(default=None, max_length=5000)
    started_on: date | None = None
    completed: bool | None = None
    finished_on: date | None = None

    @model_validator(mode="after")
    def reject_null(self):
        if any(
            getattr(self, name) is None
            for name in self.model_fields_set - {"finished_on", "total_pages"}
        ):
            raise ValueError("字段不可为空")
        return self


class Progress(Strict):
    day: date
    current_page: Page | None = None
    minutes: Minutes | None = None


class ConfirmedActivity(Activity):
    book_id: str | None = Field(default=None, min_length=1, max_length=64)
    book_page: Page | None = None
    book_minutes: Minutes | None = None

    @model_validator(mode="after")
    def check_link(self):
        if self.book_id:
            if self.category != "阅读":
                raise ValueError("只有阅读活动可关联书籍")
        elif self.book_page is not None or self.book_minutes is not None:
            raise ValueError("请先选择书籍")
        return self


class Revision(Strict):
    items: list[ConfirmedActivity] = Field(min_length=1, max_length=30)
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


class ReadingAdvice(Strict):
    observation: Literal[
        "有书正在阅读", "已有读完的书", "部分时长未知", "本时段没有阅读记录"
    ]
    action: Literal["续读一小节", "回顾读完的内容", "补记阅读时长", "制定下次阅读计划"]

    @model_validator(mode="after")
    def check_evidence(self, info):
        facts = info.context
        if not facts["completed"] and (
            self.observation == "已有读完的书" or self.action == "回顾读完的内容"
        ):
            raise ValueError("No finished book")
        if not facts["reading"] and (
            self.observation == "有书正在阅读" or self.action == "续读一小节"
        ):
            raise ValueError("No active reading")
        if facts["sessions"] and self.observation == "本时段没有阅读记录":
            raise ValueError("Unexpected empty period")
        if not facts["unknown"] and (
            self.action == "补记阅读时长" or self.observation == "部分时长未知"
        ):
            raise ValueError("No missing duration")
        return self
