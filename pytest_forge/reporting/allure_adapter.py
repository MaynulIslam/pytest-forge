"""
AllureAdapter: Thin wrapper around allure-python-commons for pytest-forge.

Provides convenience methods for attaching files, adding labels, setting
descriptions, and configuring severity — keeping test code decoupled from
the allure API surface.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional


class AllureAdapter:
    """
    Convenience wrapper around the allure-python-commons API.

    All methods are safe to call even when allure is not installed;
    they silently become no-ops in that case.
    """

    # ------------------------------------------------------------------
    # Attachments
    # ------------------------------------------------------------------

    def attach_screenshot(self, name: str, path: str) -> None:
        """
        Attach a PNG screenshot file to the current Allure report step.

        Args:
            name: Display name shown in the Allure UI.
            path: Filesystem path to the PNG file.
        """
        try:
            import allure

            file_path = Path(path)
            if not file_path.exists():
                return
            with file_path.open("rb") as fh:
                allure.attach(
                    fh.read(),
                    name=name,
                    attachment_type=allure.attachment_type.PNG,
                )
        except Exception:
            pass

    def attach_log(self, name: str, content: str) -> None:
        """
        Attach a plain-text log snippet to the current Allure report step.

        Args:
            name:    Display name shown in the Allure UI.
            content: The log text to embed.
        """
        try:
            import allure

            allure.attach(
                content,
                name=name,
                attachment_type=allure.attachment_type.TEXT,
            )
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Labels
    # ------------------------------------------------------------------

    def add_label(self, label_type: str, value: str) -> None:
        """
        Add a structured label to the current Allure test.

        Common label types: ``"environment"``, ``"feature"``, ``"story"``,
        ``"suite"``, ``"tag"``.

        Args:
            label_type: The Allure label name.
            value:      The label value.
        """
        try:
            import allure

            allure.dynamic.label(label_type, value)
        except Exception:
            pass

    def add_description(self, text: str) -> None:
        """
        Set the Markdown description for the current Allure test.

        Args:
            text: Markdown-formatted description text.
        """
        try:
            import allure

            allure.dynamic.description(text)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Severity
    # ------------------------------------------------------------------

    def set_severity(self, level: str) -> None:
        """
        Set the severity level for the current Allure test.

        Args:
            level: One of ``"blocker"``, ``"critical"``, ``"normal"``,
                   ``"minor"``, or ``"trivial"``.
        """
        try:
            import allure
            from allure_commons.types import Severity

            severity_map = {
                "blocker": Severity.BLOCKER,
                "critical": Severity.CRITICAL,
                "normal": Severity.NORMAL,
                "minor": Severity.MINOR,
                "trivial": Severity.TRIVIAL,
            }
            severity = severity_map.get(level.lower(), Severity.NORMAL)
            allure.dynamic.severity(severity)
        except Exception:
            pass
