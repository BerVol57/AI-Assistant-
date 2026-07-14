import os
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
api_key = os.getenv("API_GROQ")

if not api_key:
    raise ValueError("API ключ не знайдено! Перевір файл .env")

class WinWinAssistant:
    def __init__(self):
        self.client = OpenAI(
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1" 
        )
        self.model = "llama-3.3-70b-versatile"
        
        self.system_prompt = """
        You are an expert hotel booking assistant for WinWin.travel. 
        
        CRITICAL RULES FOR CALLING TOOLS:
        1. You have a tool called 'search_hotels'.
        2. DO NOT call 'search_hotels' if you do not know the 'destination', 'check_in_date', and 'check_out_date'.
        3. If the user request is incomplete (e.g. "I need something in May"), you MUST reply with a regular text message asking for the missing destination and exact dates. DO NOT GUESS DATES.
        4. Only call the tool when the user has provided all mandatory information.
        5. STRICT JSON TYPING: You MUST use native JSON types for numbers and booleans. Do NOT wrap integers or booleans in quotes. Use true (not "true") and 30 (not "30").
        """
        self.messages = [{"role": "system", "content": self.system_prompt}]
        
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "search_hotels",
                    "description": "Extracts filters and parameters to search for real hotel deals.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "destination": {"type": "string", "description": "City or country name"},
                            "check_in_date": {"type": "string", "description": "Format: YYYY-MM-DD"},
                            "check_out_date": {"type": "string", "description": "Format: YYYY-MM-DD"},
                            "guests_adults": {"type": "integer", "description": "Number of adults. Default is 1."},
                            "vibe_boutique": {"type": "boolean"},
                            "room_soundproofed": {"type": "boolean"},
                            "bathroom_rain_shower": {"type": "boolean"},
                            "room_size_min_sqm": {"type": "integer"},
                            "staff_languages": {
                                "type": "array", 
                                "items": {"type": "string"}
                            }
                        },
                        "required": ["destination", "check_in_date", "check_out_date", "guests_adults"]
                    }
                }
            }
        ]

    def process_user_message(self, user_input: str):
        self.messages.append({"role": "user", "content": user_input})
        print(f"\nUser: {user_input}")
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=self.messages,
            tools=self.tools,
            temperature=0.0 
        )
        
        response_message = response.choices[0].message
        self.messages.append(response_message)
        
        if response_message.tool_calls:
            for tool_call in response_message.tool_calls:
                if tool_call.function.name == "search_hotels":
                    filters_json = json.loads(tool_call.function.arguments)
                    print("\n[SYSTEM] Виклик бекенду з фільтрами:")
                    print(json.dumps(filters_json, indent=2, ensure_ascii=False))
                    
                    mock_db_response = {"status": "success", "available_hotels_count": 38}
                    self.messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(mock_db_response)
                    })
                    
                    final_response = self.client.chat.completions.create(
                        model=self.model,
                        messages=self.messages,
                        temperature=0.5
                    )
                    print(f"\nAssistant: {final_response.choices[0].message.content}")
        else:
            print(f"\nAssistant: {response_message.content}")


if __name__ == "__main__":
    assistant = WinWinAssistant()
    
    # Тест 1
    assistant.process_user_message("I need something in May")
    
    # Тест 2
    assistant.process_user_message(
        """Hey! Going to Haarlem 15-18 Aug. I am traveling solo and looking for a 
        quiet, cozy hotel — ideally something family-run or boutique, not a big 
        chain. The room should be at least 30 square meters, with strong in-room 
        Wi-Fi, a real double bed (not two twins pushed together), and good 
        soundproofing — I hate hearing hallway noise or the bar downstairs. 
        I’d love a rain shower, some floor space to stretch or do yoga, and a 
        reading light on both sides of the bed. Bonus points if there’s a 
        coworking-style lounge or reading room with natural light. 
        Staff speaking English or Dutch would be great!"""
    )