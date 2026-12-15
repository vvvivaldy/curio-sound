# Earshot в Curio Sound

**Генерация работает без моделей прослушивания.** Astra или другой ассистент переводит задачу в параметры. Встроенный [Earshot 1.0.0](../vendor/earshot/CURIO.md) вычисляет сигнал на процессоре. Доступны 922 звуковых дизайна, 252 звука банка, 99 готовых рецептов и собственные комбинации слоёв. Число 1 273 обозначает позиции в каталоге. У каждой могут быть варианты.

[Слушать «Под навесом»](../examples/earshot/walk.wav) · [Дождь и гром](../examples/earshot/roof.json) · [Шаги](../examples/earshot/gravel.recipe.json) · [Сведение](../examples/earshot/walk.timeline.json)

## Первое задание

> Астра, используй Earshot в Curio Sound. Сделай два варианта четырёх шагов по гравию за две секунды. Используй seed 19 и 35. Проверь длину, число шагов и пиковый уровень. Сохрани WAV, параметры и отчёты в новой папке проекта.

Запускайте команды из папки с `curio.py`. Можно указать полный путь к скрипту. На этом Mac зависимости уже установлены в папку библиотеки. Для нового Git-клона сначала запустите `python3 tools/setup_earshot.py` под CPython 3.12. Подробнее о [переносе](MAINTENANCE.md).

```sh
python3 curio.py earshot status
python3 curio.py earshot take --id ear-design-step-gravel --events 4 --duration-ms 2000 --seed 19 --out exports/walk/first.wav
python3 curio.py earshot take --repeat exports/walk/first.recipe.json --seed 35 --out exports/walk/second.wav
```

Сначала проверьте `mapped`, `offline` и `listening_packages`. Для этой поставки ожидаются 1 273 совпадения, автономный режим и пустой список пакетов прослушивания. Первый расчёт может занять больше времени из-за компиляции Numba. Интернет при генерации не нужен.

## Выберите способ запуска

| Задача | Команда после `python3 curio.py` | Результат |
| --- | --- | --- |
| Найти источник для вариаций | `search "шаги по гравию" --source earshot --catalog -n 3` | Короткий список с `id` и `earshot_id` |
| Один звук для монтажа | `earshot take --id design/step/gravel --out exports/step.wav` | WAV, рецепт повтора, отчёт с ID `gen-…` |
| По описанию | `earshot take "a warm soft success chime" --theme felt --out exports/ok.wav` | Один звук и объяснение выбора |
| Несколько дублей | `earshot make --sound step/gravel --n 3 --seed 12 -o exports/step.wav --json` | Три WAV с номерами, метаданные в stdout |
| Полный набор | `earshot make --set film --format wav -o exports/film` | Папка звуков и манифест |
| Рецепт из слоёв | `earshot build "rain and thunder" --part "rain on a roof" --part "distant thunder" --rounds 0 -o exports/storm.wav` | WAV и редактируемый рецепт |
| Анализ и пересинтез своей записи | `earshot fit examples/generation/pay.wav --fast --dir exports/fit` | WAV, Python-рецепт, параметры JSON, график и метрики |
| Браузер без Python | [Создать звук](GENERATION.md) | 27 типов и рецепты Curio v1 |

**Время и файлы.** У `earshot take` и [MCP](AI.md) длительность в миллисекундах. У штатных команд Earshot и внутри его слоёв время в секундах. Для штатных команд `-o` обычно задаёт аудиофайл, `--out` может означать файл отчёта. У `kit render` это папка дублей. Проверяйте `-h` и выбирайте свежие пути. Штатные команды могут перезаписать свои результаты. `take` сохраняет только в свободные имена.

## Работа с описанием и параметрами

1. Опишите одно действие, материал и характер. Русский запрос можно искать в Curio или перевести на английский для Earshot. Для звука «ноги шуршат по гравию» попробуйте `earshot sounds --search "footstep on gravel"`. Порядок слов и словарь влияют на выбор. При известном ID укажите его напрямую.
2. Сравните несколько `seed`. Удерживайте один номер для точной настройки и меняйте по одному параметру. Число событий `--events 4` даёт четыре удара внутри одного дубля. `--n 4` у `earshot make` создаёт четыре отдельных файла.
3. Сверьте `summary`, `not_in_sound`, `unknown`, `ignored` и `checks`. У некоторых ударов естественный хвост. Рецепт может закончиться раньше запрошенного предела. Для монтажа берите измеренную `duration_ms`. Поле `events_s` хранит моменты в секундах. `sync_ms` — оценка по началу сигнала, пику пролёта или старту петли. Авторскую точку можно задать в таймлайне.
4. Верните WAV, рецепт, фактическую длину и предупреждения. Техническая проверка не доказывает сходство с замыслом. Если не было доступа к аудио, сообщите, что проверили сигнал по измерениям.

| Выбор для `earshot take --id` | Что можно менять |
| --- | --- |
| `design/…` или описание | `--theme`, `--pitch C5`, `--voice`, `--material`, `--events` и восемь регуляторов от −1 до 1. Доступность зависит от дизайна |
| `bank/click/thock` и другие звуки банка | `--pitch`, `--weight` и для пролётов `--apex-ms`. Для дополнительных настроек используйте `earshot sfx render` |
| `recipe/avalanche` и другие рецепты | `--seed`, `--duration-ms`. Для настройки составляющих сохраните исходный рецепт и измените его слои |

Для дизайнов регуляторы `--bright`, `--hard`, `--ring`, `--size`, `--space`, `--width`, `--energy`, `--motion` меняют яркость, жёсткость, звонкость, масштаб, пространство, ширину, энергию и движение. Темы для семейства сигналов — `soft`, `glass`, `wood`, `felt`, `tine`, `metal`, `electric`, `digital`, `retro`. Для штатного `make` доступны также `--mono`, `--no-loop`, `--lufs` и `--dur` до 120 с. Для бесшовных петель используйте WAV или FLAC и проверьте стык.

## Слои и монтаж

```sh
python3 curio.py earshot recipe --list
python3 curio.py earshot recipe --example
python3 curio.py earshot recipe --check examples/earshot/roof.json
python3 curio.py earshot take --recipe examples/earshot/roof.json --seed 41 --out exports/roof.wav
python3 curio.py mix examples/earshot/walk.timeline.json --generated examples/earshot --out exports/walk.wav
```

- **Исходный рецепт Earshot** содержит `name` и `layers`. Пример [roof.json](../examples/earshot/roof.json) сочетает дождь по крыше с отложенным раскатом грома под фильтром. Для нового эффекта начните с 2–4 составляющих. `sound` задаёт ID дизайна без `design/`, `recipe` — имя из книги рецептов, `source` — `noise` или `sine`. В слое `pitch` задан в полутонах.
- **Движение и ритм** задаются через `at`, `gain`, `pan`, `level`, `bend`, `events`, `scatter`, `pass`, `spin` и `follow`. Например, `"pan":[-0.8,0.8]` перемещает слой слева направо. Набор допустимых полей и диапазоны доступны через `recipe --example`. Штатный `build` автоматически получает `--no-listen`. Проверьте проект слоёв вручную.
- **Рецепт повтора Curio для Earshot** содержит `"engine":"earshot-1.0.0"`. Используйте `earshot take --repeat`. Для собственного рецепта в нём сохранён исходный JSON. Браузерный редактор открывает только [Curio v1](../examples/recipe.schema.json).
- **Сведение** использует ID из отчётов `take`. Держите три файла дубля рядом. `mix --generated` повторяет синтез и проверяет WAV по SHA-256. При изменении звука обновите ID в копии таймлайна. На чужих компьютерах вычисления могут отличаться на уровне отсчётов.

## Наборы, банк и Forge

```sh
python3 curio.py earshot make --set ui --theme glass --format wav -o exports/ui
python3 curio.py earshot pack exports/ui -o exports/ui-sprite.wav
python3 curio.py earshot sfx render click/thock --seed 7 -o exports/thock.wav
python3 curio.py earshot sfx check exports/thock.wav
python3 curio.py earshot kit init --preset calm -o exports/kit.json
python3 curio.py earshot kit render exports/kit.json --out exports/kit
python3 curio.py earshot kit check exports/kit.json --out exports/kit
python3 curio.py earshot kit audition exports/kit.json --out exports/kit -o exports/audition.wav
python3 curio.py earshot forge --list
python3 curio.py earshot forge --render click --params examples/earshot/click.params.json --seeds 8 9 --dir exports/forge
```

В наборах `ui`, `game`, `arcade` и `film` соответственно 17, 22, 16 и 17 ролей. Для собственного набора используйте `make --spec`. `pack` объединяет звуки в один файл с картой времени. `kit` подбирает несколько дублей на роль, записывает точки синхронизации и собирает дорожку для прослушивания человеком. В Forge доступны рендер заданных параметров, список рецептов и проверка воспроизводимости `--check`. Автоматический поиск с оценкой модели отключён.

## Как изменить собственную запись

Для `fit` берите короткий чистый исходник и сохраняйте его авторство и условия использования. Пример работает на приложенном сигнале оплаты. Можно выбрать `--kind` из `auto`, `modal`, `spectral`, `sines`, `gesture` и `hybrid`, а две подходящие записи объединить через `fit --morph A.wav B.wav --amount 0.5`.

```sh
python3 curio.py earshot fit examples/generation/pay.wav --kind gesture --fast --dir exports/fit
python3 curio.py earshot vary exports/fit/pay_fit.json --list
python3 curio.py earshot vary exports/fit/pay_fit.json --set length=1.12 --seed 36 -o exports/longer.wav
```

`vary` читает численные параметры из JSON и показывает именно те настройки, которые доступны для данного звука. `--set` можно повторять. Сохраните stdout с параметрами для воспроизведения. Файл `.py` для этого не нужен.

## Что дают модели прослушивания

[В Earshot](https://github.com/Leonxlnx/earshot#install) CLAP и AST применяются для анализа и сопоставления звука с описанием и примерами. Они требуют около 2,2 ГБ на диске плюс дополнительные пакеты. В Curio их загрузчики исключены. Отключены `--listen`, `fit --report`, `--clap`, `--describe` и поиск с моделью-критиком. Часть этих флагов может оставаться в справке оригинального пакета.

Синтез, пересинтез, проверка уровней и предупреждения о дефектах выполняются локально. Для ассистента с доступом только к MCP есть [`curio_earshot`](AI.md). Все описанные здесь пакетные команды требуют терминала. Чат без инструментов может написать рецепт, но не запустить синтез.
