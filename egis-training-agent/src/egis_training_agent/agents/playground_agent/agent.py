"""Playground 调试 Agent。

通用型 Agent，其 SystemPrompt / 工具开关 / 技能开关 / MCP 服务均由前端配置面板
实时驱动。配置由 ``PlaygroundService`` 写入 ``PlaygroundConfigStore`` 后调用
``apply_config`` 热更新到本实例。

实时生效依据 ark 0.8.6 的每轮读取机制：
- ``_build_system_prompt`` 每轮读 ``self.config.prompt_config`` → 改属性即生效；
- ``filter_visible_tools(self.tool_registry, ...)`` 每轮读 registry → register/unregister 即生效；
- ``_match_skills`` 每轮调 ``skill_matcher.match()`` → 传 ``skill_ids`` 白名单即生效。
"""

from __future__ import annotations

import logging
import os
from dataclasses import replace
from typing import Any

from ark_agentic.core.llm.sampling import SamplingConfig
from ark_agentic.core.runtime._runner_types import RunnerConfig
from ark_agentic.core.runtime.callbacks import (
    CallbackEvent,
    CallbackResult,
    HookAction,
    RunnerCallbacks,
    merge_runner_callbacks,
)
from ark_agentic.core.tools.base import AgentTool
from ark_agentic.core.types import AgentToolResult, CustomToolEvent, ToolCall
from egis_agent_plugins import EgisBaseAgent
from egis_agent_plugins.core.tools import create_react_tools

from ...service.playground.config_store import (
    DEFAULT_SYSTEM_PROMPT,
    KnowledgeScope,
    PlaygroundConfig,
)
from ...service.playground.knowledge_tools import create_knowledge_tools
from ...service.playground.mcp_hub import PlaygroundMCPHub
from ...service.research.tools import create_research_tools
from ..meeting_agent.tools import create_meeting_agent_tools

logger = logging.getLogger(__name__)

_KNOWLEDGE_PROTOCOL = """\
# 知识库使用约束（框架约束，必须遵守）
用户已在配置面板指定知识库资料范围。回答涉及业务知识（制度/产品/培训/数据）时，
必须先调用 knowledge_search 检索，并仅依据检索结果作答；不得编造范围外或检索外的内容。
"""

_RESEARCH_PROTOCOL = """\
# Research Loop 执行协议（框架约束，必须遵守）
遇到研究、比较、趋势、分析类问题，严格按 Goal-based Research Loop 编排：
1. 调用 research_planning：它是唯一的循环调度器，会依据项目状态返回
   decision（collect / evaluate / finalize / clarify）；不得自行编造计划、
   跳过调度或直接评估或汇总。用户指定“基于某报告/文档分析”时，首次
   规划必须把对应文档分配为 research_read 通读任务，而不是靠猜 query 检索。
2. decision=collect → 同一轮按 work_items 的 tool 类型并行调用
   research_collect（混合检索）或 research_read（目标文档通读），
   均零参数、自动从 active_batch 原子认领任务，最多 3 个；批次完成后
   再次调用 research_planning 继续循环。
3. decision=evaluate → 调用 research_evaluate；评估完成后回到
   research_planning（缺口会自动回流成新任务）。
4. decision=finalize → 调用 research_finalize 得到带 [N] 引用的报告，
   再用 final_answer 原样输出；不输出研究过程话术。
5. decision=clarify → 直接向用户询问，补充知识库范围或问题细节。
每轮最多一个控制类工具（planning/evaluate/finalize），研究中断后重新
调用 research_planning 会自动断点续接。
"""


class PlaygroundAgent(EgisBaseAgent):
    """可实时调参的通用调试 Agent。"""

    agent_id = "playground_agent"
    agent_name = "Playground 调试助手"
    agent_description = "通用型调试助手，支持实时调整 SystemPrompt、工具、技能与 MCP 服务。"
    system_protocol = DEFAULT_SYSTEM_PROMPT
    # research loop（规划派发/批量取证/逐子目标评估回流/汇总）轮数需求高：
    # 8 research turn ×（派发 1 轮 + 取证 1 轮）+ 评估轮 + 汇总，默认 10 轮
    # 会在取证中途被截断。
    max_turns = int(os.getenv("PLAYGROUND_AGENT_MAX_TURNS", "40"))

    # research 工具角色划分：collect/read 是数据类（同轮可并行），其余为控制类
    #（状态机迁移，每轮只允许执行一个）。
    _RESEARCH_DATA_TOOLS = {"research_collect", "research_read"}
    _RESEARCH_CONTROL_TOOLS = {"research_planning", "research_evaluate", "research_finalize"}

    # 技能白名单：None 表示全部放行；apply_config 会写入实例属性覆盖此类属性。
    enabled_skill_ids: set[str] | None = None

    # ── 工具池 ──────────────────────────────────────────────────────

    def build_tools(self) -> list[AgentTool]:
        """返回本地业务工具池 + ReAct 编排工具（当前复用 meeting 工具，后续可扩展）。

        同时缓存工具池引用，供 ``apply_config`` 做开关 diff；并把全部工具
        置为 ``visibility="always"``——Playground 里工具可见性完全由
        register/unregister 控制，不受 active skill 门控。

        注意：``todo_write`` / ``final_answer`` 是 ReAct 编排的骨架工具——
        skill prompt 与 planning_guard 都强制要求先调 ``todo_write`` 规划、
        收尾调 ``final_answer`` 终止。若缺失，LLM 会反复调用一个不存在的
        工具直至耗尽轮次（stopped_by_limit）且拿不到最终答案。因此它们
        必须始终注册，且【不】进入 ``_local_tool_pool``——避免被前端工具
        开关误关闭。
        """
        tools = create_meeting_agent_tools()
        for tool in tools:
            tool.visibility = "always"
        self._local_tool_pool: dict[str, AgentTool] = {t.name: t for t in tools}
        # tool_registry 已由 _init_tool_registry 在调用本方法前创建。
        self._mcp_hub = PlaygroundMCPHub(self.tool_registry)

        # ReAct 编排工具（todo_write / final_answer）：始终注册，不受前端开关控制。
        react_tools = create_react_tools()
        for tool in react_tools:
            tool.visibility = "always"

        # 知识库 / Research 工具池：由配置开关驱动 register/unregister，
        # 不进 _local_tool_pool（避免被前端工具开关误关闭）。
        self._knowledge_scope = KnowledgeScope()
        self._research_enabled = False
        self._knowledge_pool = {
            t.name: t for t in create_knowledge_tools(lambda: self._knowledge_scope)
        }
        self._research_pool = {
            t.name: t
            for t in create_research_tools(self.llm, lambda: self._knowledge_scope)
        }
        for tool in [*self._knowledge_pool.values(), *self._research_pool.values()]:
            tool.visibility = "always"
        return [*tools, *react_tools]

    @property
    def mcp_hub(self) -> PlaygroundMCPHub:
        return self._mcp_hub

    @property
    def local_tool_pool(self) -> dict[str, AgentTool]:
        """本地业务工具池（不含 MCP 工具与框架工具）。"""
        return self._local_tool_pool

    # ── 系统提示词：强制追加 ReAct 收口协议 ─────────────────────

    async def _build_system_prompt(
        self, state, session_id=None, *, skill_load_mode="full", session=None,
    ):
        prompt = await super()._build_system_prompt(
            state, session_id, skill_load_mode=skill_load_mode, session=session,
        )
        return self._append_knowledge_protocol(self._append_react_protocol(prompt))

    def _is_react_enabled(self) -> bool:
        """react 技能是否在白名单内放行（白名单为 None 时全放行，react 默认启用）。

        技能 ID 可能为短名 ``react`` 或全名 ``playground_agent.react``。
        """
        if self.enabled_skill_ids is None:
            return True
        return any(
            sid == "react" or sid.endswith(".react")
            for sid in self.enabled_skill_ids
        )

    def _append_react_protocol(self, prompt: str) -> str:
        """强制追加 react skill 全文作为框架级收口约束。

        dynamic 加载模式下 skill 仅以元数据菜单注入，LLM 常不会主动
        ``read_skill``，无从得知「必须用 ``final_answer`` 收口」规则，会
        陷入 todo_write 空转直至 max_turns。react 全文与业务无关、属于
        框架级编排约束，在此追加不受前端自定义 SystemPrompt 影响。

        当前端开关关闭 react 技能时跳过追加（``apply_config`` 会同步把
        run_mode 切为 flash 隐藏 todo_write），使「关闭 react」真正生效。
        """
        if not self._is_react_enabled():
            return prompt
        if self.skill_loader is None:
            return prompt
        react = self.skill_loader.get_skill("react")
        if react is None or not react.content:
            return prompt
        return (
            f"{prompt}\n\n# ReAct 执行协议（框架约束，必须遵守）\n{react.content}"
        )

    def _append_knowledge_protocol(self, prompt: str) -> str:
        """知识库 / Research 协议按配置开关追加，每轮 _build_system_prompt 重读。"""
        scoped = self._knowledge_scope.enabled and self._knowledge_scope.library_ids
        if not scoped:
            return prompt
        prompt = f"{prompt}\n\n{_KNOWLEDGE_PROTOCOL}"
        if self._research_enabled:
            prompt = f"{prompt}\n{_RESEARCH_PROTOCOL}"
        return prompt

    # ── 技能匹配：按白名单过滤 ──────────────────────────────────────

    def _match_skills(self, state, session_id=None, *, skill_load_mode="full", session=None):
        """在父类匹配结果上按 ``enabled_skill_ids`` 白名单过滤。

        ``enabled_skill_ids`` 为 None 时全放行；否则仅保留白名单内技能。
        每轮都会被调用，因此配置修改后下一轮即生效。
        """
        skills = super()._match_skills(
            state, session_id, skill_load_mode=skill_load_mode, session=session,
        )
        if self.enabled_skill_ids is None:
            return skills
        return [s for s in skills if s.id in self.enabled_skill_ids]

    # ── 运行时热更新 ────────────────────────────────────────────────

    async def apply_config(self, cfg: PlaygroundConfig) -> dict[str, Any]:
        """把最新配置应用到运行中的 agent，返回应用结果（含 MCP 连接状态）。"""
        # 1) SystemPrompt —— 每轮 _build_system_prompt 都会重新读取。
        self.config.prompt_config.system_protocol = cfg.system_prompt

        # 2) MCP —— 先同步连接（注册/注销 MCPTool），再做工具开关 diff。
        mcp_status = await self._mcp_hub.sync(cfg.mcp_servers)

        # 3) 工具开关 —— 候选集 = 本地工具池 + 当前 MCP 工具。
        self._apply_tools(cfg.enabled_tools)

        # 4) 技能开关 —— 更新白名单，_match_skills 每轮读取。
        self.enabled_skill_ids = (
            set(cfg.enabled_skills) if cfg.enabled_skills is not None else None
        )

        # 4.5) 知识库 / Research 开关 —— 范围存实例属性（工具每轮读），
        # 工具按开关 register/unregister。
        self._knowledge_scope = cfg.knowledge
        self._research_enabled = cfg.research_enabled
        self._apply_knowledge_research()

        # 5) ReAct run_mode —— 与 react 技能开关联动。react 关闭时切为 flash：
        #    对 LLM 隐藏 todo_write 并跳过 planning_guard 的强制规划注入，
        #    使「关闭 react」真正生效。resolve_run_mode 每请求读取该环境变量，
        #    下一请求即生效（key 为 agent 级，仅影响本 agent）。
        os.environ["PLAYGROUND_AGENT_REACT_RUN_MODE"] = (
            "pro" if self._is_react_enabled() else "flash"
        )

        logger.info(
            "Playground config applied: prompt=%d chars, tools=%s, skills=%s, mcp=%d",
            len(cfg.system_prompt),
            "all" if cfg.enabled_tools is None else len(cfg.enabled_tools),
            "all" if cfg.enabled_skills is None else len(cfg.enabled_skills),
            len(mcp_status),
        )
        return {
            "mcp_servers": {
                sid: {
                    "id": st.id,
                    "url": st.url,
                    "status": st.status,
                    "error": st.error,
                    "tools": st.tools,
                }
                for sid, st in mcp_status.items()
            },
        }

    def _apply_tools(self, enabled: set[str] | None) -> None:
        """按白名单对候选工具做 register/unregister diff。

        框架工具（read_skill / subtask 等）不在候选集内，不受开关影响。
        """
        candidates: dict[str, AgentTool] = dict(self._local_tool_pool)
        for tool in self._mcp_hub.all_mcp_tools():
            candidates[tool.name] = tool

        for name, tool in candidates.items():
            should_enable = enabled is None or name in enabled
            registered = self.tool_registry.has(name)
            if should_enable and not registered:
                self.tool_registry.register(tool)
            elif not should_enable and registered:
                self.tool_registry.unregister(name)

    def _apply_knowledge_research(self) -> None:
        """按知识库范围 / research 开关 diff 注册 knowledge 与 research 工具池。

        - 知识库启用且选了库 → 注册 knowledge_search；
        - 同时 research 打开 → 再注册四阶段 research 工具；
        - 否则一律注销（每轮 filter_visible_tools 读 registry，即时生效）。
        """
        want: set[str] = set()
        if self._knowledge_scope.enabled and self._knowledge_scope.library_ids:
            want |= set(self._knowledge_pool)
            if self._research_enabled:
                want |= set(self._research_pool)
        for pool in (self._knowledge_pool, self._research_pool):
            for name, tool in pool.items():
                registered = self.tool_registry.has(name)
                if name in want and not registered:
                    self.tool_registry.register(tool)
                elif name not in want and registered:
                    self.tool_registry.unregister(name)

    # ── 采样配置 ────────────────────────────────────────────────────

    def build_sampling(self) -> SamplingConfig:
        return SamplingConfig(
            max_tokens=int(os.getenv("PLAYGROUND_AGENT_MAX_TOKENS", "4096")),
            enable_thinking=os.getenv("ENABLE_THINKING_TAGS", "").lower() in ("true", "1"),
        )

    # ── Research Loop 运行时约束 ────────────────────────────────

    def build_callbacks(self) -> RunnerCallbacks | None:
        """在 react 回调之上叠加 research 控制面闸门。

        通用执行器会把同一轮的全部工具调用并行执行——对 collect 取证
        正是所需，但对 planning/evaluate/finalize 状态迁移不安全：闸门
        只执行首个控制类调用，其余投机调用返回无害 noop，下一轮模型
        基于已提交状态继续。批次里没有 research 工具时不干预。
        """
        base = super().build_callbacks() or RunnerCallbacks()
        return merge_runner_callbacks(
            base, RunnerCallbacks(before_tool=[self._research_control_gate()])
        )

    def _research_control_gate(self):
        research_all = self._RESEARCH_DATA_TOOLS | self._RESEARCH_CONTROL_TOOLS

        async def gate(ctx, *, tool_calls, **kwargs):
            if not tool_calls or not any(c.name in research_all for c in tool_calls):
                return None  # 非研究轮，默认并行执行
            if all(c.name in self._RESEARCH_DATA_TOOLS for c in tool_calls):
                return None  # 纯取证批次，放行并行
            control = next(
                (c for c in tool_calls if c.name in self._RESEARCH_CONTROL_TOOLS),
                tool_calls[0],
            )
            # 首次规划问题缺省时由框架注入用户原文（对齐 gpt 的做法）。
            if control.name == "research_planning" and not str(
                control.arguments.get("question") or ""
            ):
                control = ToolCall(
                    id=control.id,
                    name=control.name,
                    arguments={**control.arguments, "question": ctx.user_input},
                )
            # run_hooks 不透传 context，工具上下文需自建（session.state 是 SSOT）。
            context = {
                **(ctx.session.state or {}),
                "session_id": ctx.session.session_id,
            }
            first_results = await self._tool_executor.execute(
                [control], context, handler=None
            )
            results = list(first_results)
            # OVERRIDE 路径 executor 不分发 result.events：控制工具的
            # research 过程摘要（frontend_digest）提取后经 CallbackResult.event
            # 交给 runner 派发，前端才能看到规划/评估/汇总过程。
            cb_event = None
            for evt in first_results[0].events or []:
                if isinstance(evt, CustomToolEvent) and evt.payload.get(
                    "display_type"
                ) == "research_trace":
                    cb_event = CallbackEvent(type=evt.custom_type, data=evt.payload)
                    break
            for call in tool_calls:
                if call.id == control.id:
                    continue
                results.append(AgentToolResult.json_result(call.id, {
                    "decision": "noop",
                    "reason": "control_call_serialized",
                    "next": "根据首个控制工具提交后的项目状态继续",
                }))
            return CallbackResult(
                action=HookAction.OVERRIDE, tool_results=results, event=cb_event
            )

        return gate

    def build_runner_config(self) -> RunnerConfig:
        """每轮最多 3 个工具调用：对齐 active_batch 每批 ≤3 个取证 Unit。"""
        cfg = super().build_runner_config()
        return replace(cfg, max_tool_calls_per_turn=3)
