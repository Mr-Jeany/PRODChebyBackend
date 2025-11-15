from yandex_cloud_ml_sdk import YCloudML
import json
import re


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
- Тип поездки: {country_type} (заграничная / внутренняя)
- С кем едет: {people}
- Транспорт: {transport}

ТРЕБОВАНИЯ:
1. Верни строго JSON в формате:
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
2. Сформируй 8–12 задач.
3. Все даты (date_time) должны быть ДО даты начала поездки ({start_date}).
4. Учитывай:
   - заграничность: {country_type}
   - с кем едет: {people}
   - транспорт: {transport}
   - реальное время подготовки (от текущей даты до {start_date})
5. importance:
   - high — документы, финансы, критические задачи
   - medium — важные подготовительные шаги
   - low — желательные или второстепенные задачи

Верни только JSON, без пояснений.
"""

    # Подставить данные в шаблон
    prompt = info
    print(prompt)

    # Получить ответ от модели
    raw_text = get_answer(CHECKLIST_PROMPT_TEMPLATE, prompt)  # твоя функция

    # --- НАДЕЖНО ВЫРЕЗАТЬ JSON ЧЕРЕЗ re ---
    match = re.search(r'\{[\s\S]*\}', raw_text)
    if not match:
        raise ValueError(f"No JSON found in model response: {raw_text}")

    json_str = match.group(0)

    # Декодировать JSON
    try:
        checklist_data = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}\nReturned text:\n{json_str}")

    return checklist_data
