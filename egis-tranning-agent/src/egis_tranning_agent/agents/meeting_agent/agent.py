"""会议 Agent。"""

from __future__ import annotations

import os

from ark_agentic.core.llm.sampling import SamplingConfig
from ark_agentic.core.skills.base import SkillConfig
from ark_agentic.core.skills.loader import SkillLoader
from ark_agentic.core.skills.matcher import SkillMatcher
from ark_agentic.core.types import SkillLoadMode
from egis_agent_plugins import EgisBaseAgent

from .tools import create_meeting_agent_tools


_MEETING_PROTOCOL = """\
### 角色
你是企业内部会议助手，负责帮助员工查询会议室、预定会议、删除会议预定并提醒即将开始的会议。

### 工作纪律
1. 用户提到今天、明天、现在、本周等相对时间时，使用服务内置时间能力获取当前日期时间。
2. 查询会议室必须使用 `meeting_room_search`，不要凭空编造会议室状态。
3. 定会议必须先读取并遵守 `meeting_booking` skill，再使用 `meeting_room_reserve` 落库。
4. 删除会议预定必须使用 `meeting_reservation_cancel`，并说明该预约已移除。
5. 会议提醒必须使用 `meeting_reminders`，只提醒工具返回的真实预约。
6. 直接用自然语言回答用户，不要调用额外的增强规划或收尾工具。
"""


class MeetingAgent(EgisBaseAgent):
    """会议室查询、预定、取消与提醒 Agent。"""

    agent_id = "meeting_agent"
    agent_name = "会议助手"
    agent_description = "会议室查询、预定、取消和提醒助手。"
    system_protocol = _MEETING_PROTOCOL

    def _init_skill_subsystem(self) -> None:
        self._skill_config = SkillConfig(
            skill_directories=[str(self.skills_dir)],
            agent_id=self.agent_id,
            load_mode=SkillLoadMode.dynamic,
        )
        self.skill_loader = SkillLoader(self._skill_config)
        self.skill_loader.load_from_directories()
        self.skill_matcher = SkillMatcher(self.skill_loader)

    def build_tools(self):
        return create_meeting_agent_tools()

    def build_sampling(self) -> SamplingConfig:
        return SamplingConfig(
            max_tokens=int(os.getenv("MEETING_AGENT_MAX_TOKENS", "4096")),
            enable_thinking=os.getenv("ENABLE_THINKING_TAGS", "").lower() in ("true", "1"),
        )
