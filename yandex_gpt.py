import requests


class YandexGPTClient:
    def __init__(self):
        self.api_key = "AQVNzTDpE9aJS4sS-T2TOa2txKCSE6nXsip3jxO3"  # <-- API KEY
        self.folder_id = "b1grlh2bqatdjmcl9tt0"
        self.url = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

    def complete(self, prompt):
        headers = {
            "Authorization": f"Api-Key {self.api_key}",
            "Content-Type": "application/json"
        }

        data = {
            "modelUri": f"gpt://{self.folder_id}/yandexgpt/latest",
            "completionOptions": {
                "stream": False,
                "temperature": 0.3,
                "maxTokens": 2000
            },
            "messages": [
                {
                    "role": "system",
                    "text": "Ты помощник для планирования поездок. Отвечай строго в формате JSON."
                },
                {
                    "role": "user",
                    "text": prompt
                }
            ]
        }

        response = requests.post(self.url, headers=headers, json=data)
        response.raise_for_status()
        return response.json()
