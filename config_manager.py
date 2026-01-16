import json
import os
import logging
from search_config import SearchConfig

class ConfigManager:
    FILE_NAME = "config.json"

    @classmethod
    def load_config(cls):
        if not os.path.exists(cls.FILE_NAME):
            return {}
        try:
            with open(cls.FILE_NAME, 'r') as f:
                return json.load(f)
        except Exception as e:
            logging.error(f"Failed to load config: {e}")
            return {}

    @classmethod
    def save_config(cls, data):
        try:
            with open(cls.FILE_NAME, 'w') as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            logging.error(f"Failed to save config: {e}")

    @staticmethod
    def dict_to_search_configs(search_list):
        configs = []
        for s in search_list:
            try:
                cfg = SearchConfig(
                    query=s.get('query'),
                    price_min=s.get('price_min'),
                    price_max=s.get('price_max'),
                    offers_enabled_only=s.get('offers_enabled_only', False),
                    auto_offer_enabled=s.get('auto_offer_enabled', False),
                    offer_strategy=s.get('offer_strategy', 'PERCENT'),
                    offer_value=s.get('offer_value', 0.0)
                )
                configs.append(cfg)
            except Exception:
                continue
        return configs

    @staticmethod
    def search_configs_to_dict(configs):
        data = []
        for c in configs:
            data.append({
                "query": c.query,
                "price_min": c.price_min,
                "price_max": c.price_max,
                "offers_enabled_only": c.offers_enabled_only,
                "auto_offer_enabled": c.auto_offer_enabled,
                "offer_strategy": c.offer_strategy,
                "offer_value": c.offer_value
            })
        return data
