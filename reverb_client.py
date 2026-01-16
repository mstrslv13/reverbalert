import requests
import logging

class ReverbClient:
    BASE_URL = "https://api.reverb.com/api"

    def __init__(self, api_token):
        self.api_token = api_token
        self.headers = {
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/hal+json",
            "Accept-Version": "3.0"
        }
        self.logger = logging.getLogger(__name__)

    def search_listings(self, query, price_min=None, price_max=None):
        """
        Search for listings on Reverb.
        """
        endpoint = f"{self.BASE_URL}/listings"
        params = {
            "query": query,
            # We add some default filters to ensure we get relevant, available items
            "state": "listed", 
        }

        # Note: Reverb API documentation is sometimes ambiguous on exact search params.
        # We try to pass price_min/max if supported, otherwise we filter client-side.
        # Based on common API patterns for Reverb:
        if price_min is not None:
            params["price_min"] = price_min
        if price_max is not None:
            params["price_max"] = price_max

        try:
            self.logger.info(f"API CALL: {endpoint} | Params: {params}") # PROOF OF CALL
            response = requests.get(endpoint, headers=self.headers, params=params)
            self.logger.info(f"API RESPONSE: {response.status_code}") # PROOF OF RESPONSE
            
            response.raise_for_status()
            data = response.json()
            
            listings = data.get("listings", [])
            self.logger.info(f"API RAW COUNT: {len(listings)} items returned")
            
            # Client-side filtering check (just in case the API ignores the params)
            filtered_listings = []
            filter_dropped_count = 0
            
            for item in listings:
                try:
                    price_info = item.get("price", {})
                    # Reverb API usually returns amount as string "150.00"
                    amount_raw = price_info.get("amount")
                    if amount_raw is None:
                         # Likely "Contact for Price" or similar
                         self.logger.warning(f"Item {item.get('id')} has no price amount.")
                         continue
                         
                    amount = float(amount_raw)
                    
                    if price_min is not None and amount < float(price_min):
                        # self.logger.info(f"Dropped {item.get('title')} - Price {amount} < Min {price_min}")
                        filter_dropped_count += 1
                        continue
                    if price_max is not None and amount > float(price_max):
                        # self.logger.info(f"Dropped {item.get('title')} - Price {amount} > Max {price_max}")
                        filter_dropped_count += 1
                        continue
                        
                    # Store parsed amount for easier access later
                    item['_parsed_price'] = amount
                    
                    # DEBUG: Log state if we were filtering on it
                    # if item.get('state') != 'listed':
                    #    self.logger.warning(f"Item {item.get('id')} state is '{item.get('state')}'")

                    filtered_listings.append(item)
                except (ValueError, TypeError) as e:
                    self.logger.error(f"Price parse error for item {item.get('id')}: {e}")
                    filtered_listings.append(item) # Default to include if we can't parse, so user can decide
            
            if filter_dropped_count > 0:
                self.logger.info(f"Client-side filtered {filter_dropped_count} items based on price.")
            
            self.logger.info(f"ReverbClient returning {len(filtered_listings)} items after processing.")
            return filtered_listings

        except requests.exceptions.RequestException as e:
            self.logger.error(f"Error searching Reverb: {e}")
            raise

    def check_token(self):
        """
        Simple verify call to check if token works (e.g. getting user info).
        """
        endpoint = f"{self.BASE_URL}/my/account"
        try:
            response = requests.get(endpoint, headers=self.headers)
            return response.status_code == 200
        except:
            return False
