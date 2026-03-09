"""
SlackNotifier: Sends rich Block Kit notifications to Slack.

Uses httpx for async HTTP delivery and builds colour-coded Slack messages
with pass/fail summaries, environment context, and optional screenshot links.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

import httpx

from pytest_forge.core.config import ForgeConfig


class SlackNotifier:
    """
    Sends rich Slack Block Kit messages via an incoming webhook URL.

    Only sends if ``config.slack_webhook_url`` is configured.

    Attributes:
        config: Active ForgeConfig instance.
    """

    def __init__(self, config: Optional[ForgeConfig] = None) -> None:
        """
        Initialise the notifier.

        Args:
            config: ForgeConfig instance.  Loaded automatically if omitted.
        """
        self.config: ForgeConfig = config or ForgeConfig.get_active_config()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def notify_failure(
        self,
        test_name: str,
        error_message: str,
        screenshot_url: Optional[str] = None,
    ) -> None:
        """
        Send a failure notification for a single test.

        Args:
            test_name:       The test node ID or display name.
            error_message:   The failure reason / traceback summary.
            screenshot_url:  Optional URL to a screenshot (shown as a link).
        """
        if not self.config.slack_webhook_url:
            return

        blocks: List[Dict[str, Any]] = [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": ":red_circle: Test Failed", "emoji": True},
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Test:*\n`{test_name}`"},
                    {"type": "mrkdwn", "text": f"*Environment:*\n`{self.config.environment}`"},
                ],
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Error:*\n```{error_message[:1500]}```",
                },
            },
        ]

        if screenshot_url:
            blocks.append(
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f":camera_with_flash: <{screenshot_url}|View Screenshot>",
                    },
                }
            )

        payload: Dict[str, Any] = {
            "attachments": [
                {
                    "color": "#E53E3E",  # red
                    "blocks": blocks,
                }
            ]
        }
        await self.send(payload)

    async def notify_session_summary(self, run_result: Any) -> None:
        """
        Send a session-level summary notification after all tests complete.

        Args:
            run_result: A RunResult dataclass instance from ForgeRunner.
        """
        if not self.config.slack_webhook_url:
            return

        color: str = "#38A169" if run_result.failed == 0 else "#E53E3E"
        status_icon: str = ":white_check_mark:" if run_result.failed == 0 else ":x:"
        status_text: str = "All tests passed!" if run_result.failed == 0 else "Some tests failed."

        blocks: List[Dict[str, Any]] = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{status_icon} Test Run Complete — {self.config.environment.upper()}",
                    "emoji": True,
                },
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*{status_text}*"},
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f":bar_chart: *Total:* {run_result.total}"},
                    {"type": "mrkdwn", "text": f":white_check_mark: *Passed:* {run_result.passed}"},
                    {"type": "mrkdwn", "text": f":x: *Failed:* {run_result.failed}"},
                    {"type": "mrkdwn", "text": f":fast_forward: *Skipped:* {run_result.skipped}"},
                    {"type": "mrkdwn", "text": f":stopwatch: *Duration:* {run_result.duration:.2f}s"},
                    {"type": "mrkdwn", "text": f":chart_with_upwards_trend: *Pass Rate:* {run_result.pass_rate:.1%}"},
                ],
            },
        ]

        payload: Dict[str, Any] = {
            "attachments": [{"color": color, "blocks": blocks}]
        }
        await self.send(payload)

    async def send(self, payload: Dict[str, Any]) -> None:
        """
        POST a raw payload to the configured Slack webhook URL.

        Args:
            payload: A dict representing the Slack Block Kit message.

        Raises:
            httpx.HTTPStatusError: If Slack returns a non-2xx response.
        """
        if not self.config.slack_webhook_url:
            return

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                self.config.slack_webhook_url,
                json=payload,
                headers={"Content-Type": "application/json"},
            )
            response.raise_for_status()
