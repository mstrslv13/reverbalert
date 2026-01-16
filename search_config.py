from dataclasses import dataclass, field
import uuid

@dataclass
class SearchConfig:
    query: str
    price_min: float = None
    price_max: float = None
    offers_enabled_only: bool = False
    
    # Auto-Offer logic (calculation only)
    auto_offer_enabled: bool = False
    offer_strategy: str = "PERCENT"  # OR 'FIXED'
    offer_value: float = 0.0
    
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    def __str__(self):
        filters = []
        if self.price_min: filters.append(f"Min: ${self.price_min}")
        if self.price_max: filters.append(f"Max: ${self.price_max}")
        if self.offers_enabled_only: filters.append("Offers Only")
        
        offer_str = ""
        if self.auto_offer_enabled:
            val = f"{self.offer_value}%" if self.offer_strategy == "PERCENT" else f"${self.offer_value}"
            offer_str = f" | Auto-Offer: {val} off/fixed"
            
        return f"'{self.query}' [{', '.join(filters)}]{offer_str}"
