import json
import re

from yandex_cloud_ml_sdk import YCloudML


def get_answer(sprompt, uprompt):
    sdk = YCloudML(
        folder_id="b1grlh2bqatdjmcl9tt0",
        auth="AQVNzTDpE9aJS4sS-T2TOa2txKCSE6nXsip3jxO3",
    )

    model = sdk.models.completions('yandexgpt-lite')
    model.configure(
        temperature=0.3,
        max_tokens=2000,
    )

    messages = [
        {'role': 'system', 'text': sprompt},
        {'role': 'user', 'text': uprompt},
    ]

    operation = model.run_deferred(messages)
    result = operation.wait()
    return result.text



def get_gpt_tasks(info):
    CHECKLIST_PROMPT_TEMPLATE = """
Создай персонализированный чеклист задач перед поездкой. Ответ строго в формате JSON.

ДАННЫЕ:
- Дата начала поездки: {start_date}
- Дата окончания поездки: {end_date}
- Город назначения: {city}
- Тип поездки: {country_type}
- С кем едет: {people}
- Транспорт: {transport}
- Дата создания поездки: {create_date}

ТРЕБОВАНИЯ:

1. Формат ответа.
Верни строго JSON:
{
  "checklist": [
    {
      "category": "base|documents|health|communication|clothing|booking|children|other",
      "title": "Краткое название",
      "description": "Что нужно сделать",
      "date_time": "YYYY-MM-DD",
      "importance": "low|medium|high"
    }
  ]
}

2. Количество задач.
Сформируй 8-12

3. Правильные даты выполнения.
Все задачи должны быть строго в диапазоне между датой создания поездки ({create_date}) и днём перед её началом ({start_date}).
Ты можешь ставить задачи на день создания поездки.

4. Логичное распределение задач по дням.
Задачи должны быть распределены оптимально по важности
Если на задачу нужно большое количество времени, замени её на задачу формата 'Проверь выполнено ли...'
Задача не должна стоять во время поездки, если её надо выполнить ДО ПОЕЗДКИ

5. Учитывай контекст:
- Заграничная поездка → документы, страховка, возможно виза.
- Семья → задачи для детей.
- Транспорт plane → учти билеты, багаж, регистрацию.
- Город назначения {city} → учти связь, розетки, климат и другое.

6. importance:
- high — документы, страховка, билеты, финансы, отель.
- medium — аптечка, одежда, SIM-карта.
- low — мелкие или необязательные задачи.

Верни только JSON, без пояснений.
"""

    prompt = info
    print(prompt)

    raw_text = get_answer(CHECKLIST_PROMPT_TEMPLATE, prompt)

    match = re.search(r'\{[\s\S]*\}', raw_text)
    if not match:
        raise ValueError(f"No JSON found in model response: {raw_text}")

    json_str = match.group(0)

    try:
        checklist_data = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}\nReturned text:\n{json_str}")

    return checklist_data

def get_gpt_task_from_user(prompt):
    CHECKLIST_PROMPT_TEMPLATE = """
    Создай задачу для поездки по промпту пользователя. Ответ строго в формате JSON.

    ДАННЫЕ:
    - Дата начала поездки: {start_date}
    - Дата окончания поездки: {end_date}
    - Город назначения: {city}
    - Тип поездки: {country_type}
    - С кем едет: {people}
    - Транспорт: {transport}
    - Дата создания поездки: {create_date}

    ТРЕБОВАНИЯ:

    1. Формат ответа.
    Верни строго JSON:
        {
          "category": "base|documents|health|communication|clothing|booking|children|other",
          "title": "Краткое название",
          "description": "Что нужно сделать",
          "date_time": "YYYY-MM-DD",
          "importance": "low|medium|high"
        }

    2. Количество задач.
    Сформируй 1

    3. Правильные даты выполнения.
    Задача должна быть строго в диапазоне между датой создания поездки ({create_date}) и днём перед её началом ({start_date}).
    Ставь задачу в логичное место. Например, собрать вещи перед датой поездки, а подготовить заранее. НО НЕ РАНЬШЕ ДАТЫ СОЗДАНИЯ ЗАДАЧИ

    4. Логичное распределение задач по дням.
    Если на задачу нужно большое количество времени, замени её на задачу формата 'Проверь выполнено ли...'
    Задача не должна стоять во время поездки, если её надо выполнить ДО ПОЕЗДКИ

    5. Учитывай контекст:
    - Заграничная поездка → документы, страховка, возможно виза.
    - Семья → задачи для детей.
    - Транспорт plane → учти билеты, багаж, регистрацию.
    - Город назначения {city} → учти связь, розетки, климат и другое.

    6. importance:
    - high — документы, страховка, билеты, финансы, отель.
    - medium — аптечка, одежда, SIM-карта.
    - low — мелкие или необязательные задачи.

    Верни только JSON, без пояснений.
    """

    print(prompt)

    raw_text = get_answer(CHECKLIST_PROMPT_TEMPLATE, prompt)

    match = re.search(r'\{[\s\S]*\}', raw_text)
    if not match:
        raise ValueError(f"No JSON found in model response: {raw_text}")

    json_str = match.group(0)

    try:
        result_date = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}\nReturned text:\n{json_str}")

    return result_date