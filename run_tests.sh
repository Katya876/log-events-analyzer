#!/usr/bin/env bash
# Запуск тестов и формирование HTML-отчётов одной командой.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p reports
python3 -m pytest \
  --cov=log_analyzer \
  --cov-report=html:reports/coverage \
  --cov-report=term-missing \
  --html=reports/tests.html \
  --self-contained-html
