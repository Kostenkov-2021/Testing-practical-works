# Тесты

```
tests/
├── unit/              модульные тесты PricingService
├── mocks/             тесты OrderService.checkout с моками
├── api/               тесты HTTP API через TestClient
├── property/          property-based тесты Hypothesis
├── MUTATION_REPORT.md отчёт по mutation testing
└── DISCREPANCIES.md   расхождения код ↔ ТЗ
```

## Запуск

```bash
pip install -r requirements.txt
pytest tests -v
```
