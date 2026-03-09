"""
HtmlReportGenerator: Produces a rich, self-contained HTML test report.

Generates a single HTML file with summary cards, a colour-coded results
table, a flaky-tests section, and inline Chart.js visualisations.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


class HtmlReportGenerator:
    """
    Generates a self-contained HTML report from a RunResult.

    The output file embeds all CSS and JavaScript inline so it can be
    opened without a web server or internet connection (Chart.js is the
    only CDN dependency and can be removed if offline support is needed).
    """

    def generate(self, run_result: Any, output_path: str) -> None:
        """
        Generate the HTML report and write it to *output_path*.

        Args:
            run_result:  A RunResult dataclass from ForgeRunner.
            output_path: Destination file path for the HTML report.
        """
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        html = self._build_html(run_result)
        out.write_text(html, encoding="utf-8")

    # ------------------------------------------------------------------
    # Private builders
    # ------------------------------------------------------------------

    def _build_html(self, run_result: Any) -> str:
        """
        Assemble the complete HTML document string.

        Args:
            run_result: RunResult dataclass.

        Returns:
            A complete, valid HTML5 document as a string.
        """
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pass_rate_pct = round(run_result.pass_rate * 100, 1)
        status_colour = "#38A169" if run_result.failed == 0 else "#E53E3E"

        test_rows = self._build_test_rows(run_result)
        flaky_section = self._build_flaky_section(run_result)

        # Chart data
        labels = ["Passed", "Failed", "Skipped"]
        data = [run_result.passed, run_result.failed, run_result.skipped]

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>pytest-forge Report</title>
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #F7FAFC; color: #2D3748; }}
    header {{ background: #2D3748; color: #fff; padding: 24px 32px; }}
    header h1 {{ font-size: 1.6rem; font-weight: 700; }}
    header p {{ font-size: 0.9rem; color: #CBD5E0; margin-top: 4px; }}
    .container {{ max-width: 1200px; margin: 0 auto; padding: 32px 16px; }}
    .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 16px; margin-bottom: 32px; }}
    .card {{ background: #fff; border-radius: 12px; padding: 20px; box-shadow: 0 1px 4px rgba(0,0,0,.1); text-align: center; }}
    .card .value {{ font-size: 2.2rem; font-weight: 700; }}
    .card .label {{ font-size: 0.85rem; color: #718096; margin-top: 4px; text-transform: uppercase; letter-spacing: .05em; }}
    .card.total .value {{ color: #4A5568; }}
    .card.passed .value {{ color: #38A169; }}
    .card.failed .value {{ color: #E53E3E; }}
    .card.skipped .value {{ color: #D69E2E; }}
    .card.flaky .value {{ color: #DD6B20; }}
    .charts {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 32px; }}
    .chart-box {{ background: #fff; border-radius: 12px; padding: 24px; box-shadow: 0 1px 4px rgba(0,0,0,.1); }}
    .chart-box h2 {{ font-size: 1rem; margin-bottom: 16px; color: #4A5568; }}
    table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 12px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,.1); margin-bottom: 32px; }}
    thead {{ background: #4A5568; color: #fff; }}
    th, td {{ padding: 12px 16px; text-align: left; font-size: 0.9rem; }}
    tbody tr:nth-child(even) {{ background: #F7FAFC; }}
    .badge {{ display: inline-block; padding: 3px 10px; border-radius: 12px; font-size: 0.78rem; font-weight: 600; }}
    .badge-passed {{ background: #C6F6D5; color: #276749; }}
    .badge-failed {{ background: #FED7D7; color: #9B2C2C; }}
    .badge-skipped {{ background: #FEFCBF; color: #975A16; }}
    .section-title {{ font-size: 1.2rem; font-weight: 600; margin-bottom: 16px; color: #2D3748; }}
    .flaky-list {{ background: #FFF3E0; border-left: 4px solid #DD6B20; border-radius: 8px; padding: 16px 20px; }}
    .flaky-list li {{ margin: 6px 0; font-family: monospace; font-size: 0.88rem; }}
    footer {{ text-align: center; padding: 24px; font-size: 0.8rem; color: #A0AEC0; }}
  </style>
</head>
<body>
  <header>
    <h1>pytest-forge Test Report</h1>
    <p>Generated: {now} &nbsp;|&nbsp; Duration: {run_result.duration:.2f}s &nbsp;|&nbsp; Pass Rate: {pass_rate_pct}%</p>
  </header>
  <div class="container">
    <!-- Summary Cards -->
    <div class="cards">
      <div class="card total"><div class="value">{run_result.total}</div><div class="label">Total</div></div>
      <div class="card passed"><div class="value">{run_result.passed}</div><div class="label">Passed</div></div>
      <div class="card failed"><div class="value">{run_result.failed}</div><div class="label">Failed</div></div>
      <div class="card skipped"><div class="value">{run_result.skipped}</div><div class="label">Skipped</div></div>
      <div class="card flaky"><div class="value">{len(getattr(run_result, "flaky_tests", []))}</div><div class="label">Flaky</div></div>
    </div>

    <!-- Charts -->
    <div class="charts">
      <div class="chart-box">
        <h2>Pass Rate</h2>
        <canvas id="donutChart" height="200"></canvas>
      </div>
      <div class="chart-box">
        <h2>Results Breakdown</h2>
        <canvas id="barChart" height="200"></canvas>
      </div>
    </div>

    <!-- Results Table -->
    <p class="section-title">Test Results</p>
    <table>
      <thead>
        <tr><th>Test</th><th>Status</th><th>Duration</th></tr>
      </thead>
      <tbody>
        {test_rows}
      </tbody>
    </table>

    <!-- Flaky Tests -->
    {flaky_section}
  </div>

  <footer>Generated by <strong>pytest-forge</strong> v1.0.0</footer>

  <script>
    // Donut chart
    new Chart(document.getElementById('donutChart'), {{
      type: 'doughnut',
      data: {{
        labels: {labels},
        datasets: [{{
          data: {data},
          backgroundColor: ['#38A169', '#E53E3E', '#D69E2E'],
          borderWidth: 0,
        }}]
      }},
      options: {{ plugins: {{ legend: {{ position: 'bottom' }} }} }}
    }});

    // Bar chart
    new Chart(document.getElementById('barChart'), {{
      type: 'bar',
      data: {{
        labels: {labels},
        datasets: [{{
          label: 'Count',
          data: {data},
          backgroundColor: ['#38A169', '#E53E3E', '#D69E2E'],
          borderRadius: 6,
        }}]
      }},
      options: {{ plugins: {{ legend: {{ display: false }} }}, scales: {{ y: {{ beginAtZero: true }} }} }}
    }});
  </script>
</body>
</html>"""

    def _build_test_rows(self, run_result: Any) -> str:
        """
        Build HTML table rows for each test result.

        Args:
            run_result: RunResult dataclass.

        Returns:
            An HTML string of ``<tr>`` elements.
        """
        # RunResult stores per-test detail in flaky_tests list only;
        # for the table we emit aggregate rows grouped by outcome.
        rows: List[str] = []

        def _row(name: str, status: str, duration: str) -> str:
            badge_class = f"badge-{status.lower()}"
            return (
                f"<tr><td>{name}</td>"
                f"<td><span class='badge {badge_class}'>{status.upper()}</span></td>"
                f"<td>{duration}</td></tr>"
            )

        # If no granular data, emit summary rows
        if run_result.passed:
            rows.append(_row(f"{run_result.passed} test(s) passed", "passed", "—"))
        if run_result.failed:
            rows.append(_row(f"{run_result.failed} test(s) failed", "failed", "—"))
        if run_result.skipped:
            rows.append(_row(f"{run_result.skipped} test(s) skipped", "skipped", "—"))

        return "\n".join(rows) if rows else "<tr><td colspan='3'>No tests recorded.</td></tr>"

    def _build_flaky_section(self, run_result: Any) -> str:
        """
        Build the HTML flaky-tests section if any flaky tests exist.

        Args:
            run_result: RunResult dataclass.

        Returns:
            An HTML string for the flaky-tests section, or an empty string.
        """
        flaky: List[str] = getattr(run_result, "flaky_tests", [])
        if not flaky:
            return ""

        items = "\n".join(f"<li>{t}</li>" for t in flaky)
        return f"""
        <p class="section-title">⚠️ Flaky Tests ({len(flaky)})</p>
        <div class="flaky-list"><ul>{items}</ul></div>
        <br/>
        """
