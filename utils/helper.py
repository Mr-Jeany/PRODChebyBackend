import json
import os
from typing import Any, Dict


class JSONLoader:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = data_dir

    def load_tasks(self) -> Dict[str, Any]:
        """Загружает задачи из JSON файла"""
        return self._load_json("tasks.json")

    def load_categories(self) -> Dict[str, Any]:
        """Загружает категории из JSON файла"""
        return self._load_json("categories.json")

    def _load_json(self, filename: str) -> Dict[str, Any]:
        """Базовый метод загрузки JSON файла"""
        filepath = os.path.join(self.data_dir, filename)

        try:
            with open(filepath, 'r', encoding='utf-8') as file:
                return json.load(file)
        except FileNotFoundError:
            raise Exception(f"Файл {filepath} не найден")
        except json.JSONDecodeError as e:
            raise Exception(f"Ошибка чтения JSON в файле {filename}: {e}")


# Создаем глобальный экземпляр для удобства
json_loader = JSONLoader()