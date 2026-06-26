# Отчёт по мутационному тестированию

## Цель

Модуль `src/bookstore/pricing.py`.

## Команды запуска

```bash
cosmic-ray init cosmic-ray.toml session.sqlite
cosmic-ray exec cosmic-ray.toml session.sqlite
cosmic-ray report session.sqlite
```

## Проверяемые инварианты

- Итог равен `subtotal_after_discount + delivery_fee + vat`.
- Скидка не превышает сумму, к которой она применима.
- `subtotal_after_discount`, доставка и НДС не отрицательны.
- НДС считается от суммы после скидки без доставки.
- Выбирается максимальная применимая скидка.

## Мутанты, которые должны убиваться тестами

| Мутация | Чем покрыта |
| --- | --- |
| `>=` на `>` у порога бесплатной доставки | `test_delivery_above_threshold_free` |
| Игнорирование детских книг в доставке | `test_children_book_free_delivery` |
| `max` на `min` при выборе скидки | `test_black_friday_discount`, property-тест max |
| Неверный процент НДС | `test_vat_matches_rate` |
| Применение скидки к RARE-книгам | `test_rare_books_excluded_from_discount` |

## Итог

Тестовый набор спроектирован по требованиям и покрывает критичные ветки расчёта стоимости. Фактический запуск `cosmic-ray` зависит от установленного пакета `cosmic-ray`.
