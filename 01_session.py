# Databricks notebook source

# MAGIC %md
# MAGIC # Session 1: From LLM to AI Agent — Step by Step
# MAGIC
# MAGIC We're going to build an AI travel assistant for Morocco, one layer at a time.
# MAGIC Each step adds a new capability. By the end, you'll see exactly why each layer matters.
# MAGIC
# MAGIC ```
# MAGIC Step 1: Talk to an LLM            → It can chat, but it guesses a lot
# MAGIC Step 2: Add a system prompt        → Now it has a personality and rules
# MAGIC Step 3: Add tools                  → Now it can look up REAL information
# MAGIC Step 4: Add memory                 → Now it remembers what you said before
# MAGIC Step 5: Compare all versions       → See the difference side by side
# MAGIC Step 6: Evaluate                   → Score each version objectively
# MAGIC ```
# MAGIC
# MAGIC > **Before you start:** Attach **Serverless** compute (top-right corner → Connect → Serverless)

# COMMAND ----------

# MAGIC %pip install openai
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

# Run this once — it connects your notebook to the AI models
from openai import OpenAI
import json, os

client = OpenAI(
    api_key=os.environ.get("DATABRICKS_TOKEN", dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiToken().get()),
    base_url=os.environ.get("DATABRICKS_HOST", dbutils.notebook.entry_point.getDbutils().notebook().getContext().apiUrl().get()) + "/serving-endpoints"
)

MODEL = "databricks-meta-llama-3-3-70b-instruct"
print("✅ Connected! Ready to go.")

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Step 1: Talk to an LLM
# MAGIC
# MAGIC An LLM (Large Language Model) is an AI that understands and generates text.
# MAGIC Let's send it a message and see what comes back.

# COMMAND ----------

response = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "user", "content": "What are the best places to visit in Morocco?"}
    ]
)

print(response.choices[0].message.content)

# COMMAND ----------

# MAGIC %md
# MAGIC The LLM answered! But notice:
# MAGIC - It gave **generic** suggestions (things you'd find on Google)
# MAGIC - It might have **made up** details (opening hours, prices)
# MAGIC - It has **no idea** who you are or what you like
# MAGIC
# MAGIC Let's fix that, one step at a time.

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Step 2: Add a System Prompt
# MAGIC
# MAGIC A **system prompt** is like a job description for the AI.
# MAGIC It tells the model WHO it is and HOW to behave.
# MAGIC
# MAGIC Watch how the same question gets a completely different answer.

# COMMAND ----------

# WITHOUT system prompt (what we just did)
response_no_prompt = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "user", "content": "I want to visit Morocco for 3 days, what should I do?"}
    ]
)

print("🤖 WITHOUT system prompt:")
print(response_no_prompt.choices[0].message.content[:500])

# COMMAND ----------

# WITH system prompt
response_with_prompt = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": """You are Yassine, a friendly Moroccan travel guide born in Fes.
You give insider tips that only locals know — hidden riads, street food spots, best times to visit.
You speak enthusiastically, like you're talking to a friend.
Always include at least one tip about food.
Keep answers short (under 150 words)."""},
        {"role": "user", "content": "I want to visit Morocco for 3 days, what should I do?"}
    ]
)

print("🤖 WITH system prompt (Yassine the local guide):")
print(response_with_prompt.choices[0].message.content)

# COMMAND ----------

# MAGIC %md
# MAGIC **Same question. Completely different answer.**
# MAGIC
# MAGIC - Without prompt: generic Wikipedia-style response
# MAGIC - With prompt: personal, opinionated, with local flavor
# MAGIC
# MAGIC The system prompt changed nothing in the model itself — it just changed the INSTRUCTIONS.
# MAGIC This is called **prompt engineering** and it's the #1 skill in AI today.
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Try it yourself: change the system prompt below and re-run

# COMMAND ----------

# Change this prompt to anything you want!
my_prompt = """You are a sarcastic Moroccan grandmother who gives travel advice
but always complains that young people don't appreciate Morocco enough.
You mix French and English words sometimes."""

response = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": my_prompt},
        {"role": "user", "content": "I want to visit Morocco for 3 days, what should I do?"}
    ]
)

print(response.choices[0].message.content)

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Step 3: Add Tools
# MAGIC
# MAGIC Our AI gives nice advice, but it **makes things up**. Ask it for a hotel price
# MAGIC and it'll invent one. Ask for today's weather and it'll guess.
# MAGIC
# MAGIC **Tools** fix this. A tool is a Python function the AI can call to get REAL data.
# MAGIC
# MAGIC Think of it this way:
# MAGIC - Without tools: "I think a riad in Fes costs around 500 DH" ← might be wrong
# MAGIC - With tools: *checks database* "Riad Fes Maya is 450 DH/night with a 4.8 rating" ← real data

# COMMAND ----------

# Our "database" — in real life this would be a real database (Unity Catalog, SQL, API...)
# For this workshop, we use a Python dictionary to keep things simple.

MOROCCO_DATA = {
    "hotels": {
        "fes": [
            {"name": "Riad Fes Maya", "price_dh": 450, "rating": 4.8, "type": "traditional riad"},
            {"name": "Hotel Sahrai", "price_dh": 1200, "rating": 4.5, "type": "luxury hotel"},
            {"name": "Dar Bensouda", "price_dh": 650, "rating": 4.9, "type": "boutique riad"},
        ],
        "marrakech": [
            {"name": "Riad Yasmine", "price_dh": 550, "rating": 4.7, "type": "instagram-famous riad"},
            {"name": "La Mamounia", "price_dh": 3500, "rating": 4.9, "type": "legendary palace"},
            {"name": "Riad Kniza", "price_dh": 800, "rating": 4.6, "type": "charming riad"},
        ],
        "chefchaouen": [
            {"name": "Casa Perleta", "price_dh": 350, "rating": 4.8, "type": "blue city gem"},
            {"name": "Lina Ryad & Spa", "price_dh": 700, "rating": 4.7, "type": "spa retreat"},
        ],
    },
    "restaurants": {
        "fes": [
            {"name": "Cafe Clock", "specialty": "camel burger", "price_range": "80-150 DH", "rating": 4.6},
            {"name": "The Ruined Garden", "specialty": "tagine & garden dining", "price_range": "120-200 DH", "rating": 4.8},
        ],
        "marrakech": [
            {"name": "Nomad", "specialty": "modern Moroccan", "price_range": "100-180 DH", "rating": 4.5},
            {"name": "Le Jardin", "specialty": "hidden garden restaurant", "price_range": "90-160 DH", "rating": 4.7},
        ],
    },
    "activities": {
        "fes": ["Medina guided tour (200 DH)", "Leather tanneries visit (free, tip expected)", "Cooking class (350 DH)", "Bou Inania Madrasa (20 DH)"],
        "marrakech": ["Jemaa el-Fnaa at sunset (free)", "Jardin Majorelle (70 DH)", "Hammam experience (250 DH)", "Atlas Mountains day trip (400 DH)"],
        "chefchaouen": ["Blue city photography walk (free)", "Akchour waterfalls hike (free)", "Spanish mosque sunset (free)"],
    }
}

print(f"✅ Database loaded: {len(MOROCCO_DATA['hotels'])} cities with hotels, restaurants, and activities")

# COMMAND ----------

# MAGIC %md
# MAGIC ### Now let's create the tools — simple Python functions

# COMMAND ----------

# Tool 0: Get REAL weather from a public API (Open-Meteo — free, no API key!)
import requests

# Coordinates of Moroccan cities
CITY_COORDS = {
    "fes": (34.03, -4.98),
    "marrakech": (31.63, -8.01),
    "chefchaouen": (35.17, -5.26),
    "casablanca": (33.57, -7.59),
    "rabat": (34.02, -6.83),
    "tangier": (35.77, -5.80),
    "essaouira": (31.51, -9.77),
    "merzouga": (31.08, -4.01),
}

def get_weather(city: str) -> str:
    """Get current weather for a Moroccan city using the Open-Meteo API (free, no key needed)."""
    city_lower = city.lower().strip()
    coords = CITY_COORDS.get(city_lower)
    if not coords:
        return json.dumps({"error": f"City '{city}' not found. Available: {list(CITY_COORDS.keys())}"})

    lat, lon = coords
    url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        f"&timezone=Africa/Casablanca&forecast_days=3"
    )

    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()

        # Translate weather codes to human-readable text
        weather_codes = {
            0: "Clear sky ☀️", 1: "Mainly clear 🌤️", 2: "Partly cloudy ⛅",
            3: "Overcast ☁️", 45: "Foggy 🌫️", 51: "Light drizzle 🌦️",
            61: "Light rain 🌧️", 63: "Moderate rain 🌧️", 80: "Rain showers 🌧️",
            95: "Thunderstorm ⛈️",
        }
        current = data.get("current", {})
        daily = data.get("daily", {})

        weather_desc = weather_codes.get(current.get("weather_code", -1), "Unknown")

        result = {
            "city": city,
            "current": {
                "temperature_c": current.get("temperature_2m"),
                "humidity_pct": current.get("relative_humidity_2m"),
                "wind_kmh": current.get("wind_speed_10m"),
                "condition": weather_desc,
            },
            "forecast_3_days": []
        }
        for i in range(min(3, len(daily.get("time", [])))):
            result["forecast_3_days"].append({
                "date": daily["time"][i],
                "max_c": daily["temperature_2m_max"][i],
                "min_c": daily["temperature_2m_min"][i],
                "rain_chance_pct": daily["precipitation_probability_max"][i],
            })

        return json.dumps(result, indent=2)

    except Exception as e:
        return json.dumps({"error": f"Could not fetch weather: {str(e)}"})


# Test it right now!
print("🌤️ Current weather in Marrakech:")
print(get_weather("marrakech"))

# COMMAND ----------

# MAGIC %md
# MAGIC That's **live data** from the internet! Not made up. Not from our dictionary.
# MAGIC This is a REAL API call to [Open-Meteo](https://open-meteo.com) — free, no API key needed.
# MAGIC
# MAGIC **This is the power of tools**: your agent can reach out to the real world.
# MAGIC - Tool 0 calls a **public API** (weather)
# MAGIC - Tools 1-3 query a **local database** (hotels, restaurants, activities)
# MAGIC - In production, tools can call **anything**: SQL databases, CRMs, email servers, calendars...

# COMMAND ----------

# Tool 1: Search hotels
def search_hotels(city: str, max_price: int = 99999) -> str:
    """Find hotels in a Moroccan city, optionally filtered by max price."""
    city = city.lower()
    hotels = MOROCCO_DATA["hotels"].get(city, [])
    results = [h for h in hotels if h["price_dh"] <= max_price]
    if not results:
        return json.dumps({"message": f"No hotels found in {city} under {max_price} DH"})
    return json.dumps(results, indent=2)

# Tool 2: Search restaurants
def search_restaurants(city: str) -> str:
    """Find recommended restaurants in a Moroccan city."""
    city = city.lower()
    restaurants = MOROCCO_DATA["restaurants"].get(city, [])
    if not restaurants:
        return json.dumps({"message": f"No restaurant data for {city}"})
    return json.dumps(restaurants, indent=2)

# Tool 3: Get activities
def get_activities(city: str) -> str:
    """Get recommended activities and their prices for a Moroccan city."""
    city = city.lower()
    activities = MOROCCO_DATA["activities"].get(city, [])
    if not activities:
        return json.dumps({"message": f"No activity data for {city}"})
    return json.dumps(activities, indent=2)


# Test them manually
print("Hotels in Fes under 600 DH:")
print(search_hotels("fes", 600))

# COMMAND ----------

# MAGIC %md
# MAGIC ### Tell the AI about the tools
# MAGIC
# MAGIC The AI doesn't see your Python code. You need to DESCRIBE the tools
# MAGIC in a JSON format so it knows what's available and when to use each one.

# COMMAND ----------

tools = [
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Get current weather and 3-day forecast for a Moroccan city. Uses live data from the internet. Use this when the user asks about weather, what to pack, or what to wear.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name (fes, marrakech, chefchaouen, casablanca, rabat, tangier, essaouira, merzouga)"}
        }, "required": ["city"]}}},

    {"type": "function", "function": {
        "name": "search_hotels",
        "description": "Find hotels in a Moroccan city. Can filter by maximum price per night in DH.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name (fes, marrakech, chefchaouen)"},
            "max_price": {"type": "integer", "description": "Maximum price per night in DH (optional)"}
        }, "required": ["city"]}}},

    {"type": "function", "function": {
        "name": "search_restaurants",
        "description": "Find recommended restaurants in a Moroccan city.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name"}
        }, "required": ["city"]}}},

    {"type": "function", "function": {
        "name": "get_activities",
        "description": "Get recommended activities and their prices for a Moroccan city.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City name"}
        }, "required": ["city"]}}},
]

print(f"✅ {len(tools)} tools registered: {[t['function']['name'] for t in tools]}")

# COMMAND ----------

# MAGIC %md
# MAGIC ### The agent: LLM + system prompt + tools
# MAGIC
# MAGIC Now we let the AI DECIDE when to use a tool. Watch what happens.

# COMMAND ----------

SYSTEM_PROMPT = """You are Yassine, a friendly Moroccan travel guide born in Fes.
You have access to tools that give you real hotel, restaurant, activity, and LIVE WEATHER data.
ALWAYS use your tools to look up real information — never guess prices, ratings, or weather.
When someone asks about a trip, check the weather so you can advise what to pack.
Give insider tips alongside the data. Keep answers concise and helpful."""

def travel_agent(user_message: str) -> str:
    """Our travel agent: LLM + prompt + tools (but no memory yet)."""

    tool_map = {
        "get_weather": get_weather,
        "search_hotels": search_hotels,
        "search_restaurants": search_restaurants,
        "get_activities": get_activities,
    }

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_message}
    ]

    # The agent might call tools multiple times
    for _ in range(5):
        response = client.chat.completions.create(
            model=MODEL, messages=messages, tools=tools, max_tokens=700
        )
        msg = response.choices[0].message

        # If no tool calls, the agent is done
        if not msg.tool_calls:
            return msg.content

        # Execute each tool the AI requested
        messages.append(msg)
        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments)
            print(f"  🔧 Agent calls: {name}({args})")
            result = tool_map[name](**args)
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

    return "Agent couldn't finish in 5 steps."

print("✅ Travel agent ready!")

# COMMAND ----------

# Ask about weather — the agent will call the LIVE weather API
print(travel_agent("What's the weather like in Marrakech right now? Should I pack a jacket?"))

# COMMAND ----------

# Ask about hotels — the agent will use the search_hotels tool
print(travel_agent("I'm looking for a budget riad in Fes, under 500 DH per night"))

# COMMAND ----------

# Ask about a full day — the agent might use multiple tools
print(travel_agent("What should I do in Marrakech tomorrow? I need a hotel, food, and activities."))

# COMMAND ----------

# Ask a general question — the agent should NOT use tools (it doesn't need them)
print(travel_agent("What's the best time of year to visit Morocco?"))

# COMMAND ----------

# MAGIC %md
# MAGIC ### Did you notice?
# MAGIC
# MAGIC - "Weather in Marrakech" → agent called `get_weather` → **live data from the internet**
# MAGIC - "Budget riad in Fes" → agent called `search_hotels` with `max_price=500` → **real prices from our database**
# MAGIC - "Full day in Marrakech" → agent called **multiple tools** → complete itinerary with real data
# MAGIC - "Best time to visit" → agent answered from its own knowledge → **no tools needed**
# MAGIC
# MAGIC **The agent DECIDES when to use tools and WHICH ones.** That's what makes it smart.
# MAGIC
# MAGIC Two types of tools:
# MAGIC - `get_weather` → calls a **public API** on the internet (live data)
# MAGIC - `search_hotels`, `search_restaurants`, `get_activities` → queries a **local database** (our dictionary)
# MAGIC
# MAGIC In production, you could add tools for anything: SQL databases, CRMs, calendars, email...

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Step 4: Add Memory
# MAGIC
# MAGIC Try this conversation with our current agent:

# COMMAND ----------

# Conversation attempt — watch what goes WRONG
print("--- Message 1 ---")
print(travel_agent("I'm planning a trip to Fes with my wife for our anniversary"))

print("\n--- Message 2 ---")
print(travel_agent("What restaurants do you recommend?"))

print("\n--- Message 3 ---")
print(travel_agent("Actually, can you suggest something more romantic?"))

# COMMAND ----------

# MAGIC %md
# MAGIC **Problem:** Each call starts fresh. Message 2 doesn't know we're going to Fes.
# MAGIC Message 3 doesn't know we want restaurants.
# MAGIC
# MAGIC The LLM has NO memory between calls. It's like talking to someone who forgets
# MAGIC everything after each sentence.
# MAGIC
# MAGIC **The fix:** Keep ALL messages in a list and send them every time.
# MAGIC That's it. That's "memory."

# COMMAND ----------

class TravelAgentWithMemory:
    """Same agent, but it remembers the conversation."""

    def __init__(self):
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        self.tool_map = {
            "get_weather": get_weather,
            "search_hotels": search_hotels,
            "search_restaurants": search_restaurants,
            "get_activities": get_activities,
        }

    def chat(self, user_message: str) -> str:
        # Add the new message to the FULL conversation history
        self.messages.append({"role": "user", "content": user_message})

        for _ in range(5):
            response = client.chat.completions.create(
                model=MODEL, messages=self.messages, tools=tools, max_tokens=700
            )
            msg = response.choices[0].message

            if not msg.tool_calls:
                self.messages.append({"role": "assistant", "content": msg.content})
                return msg.content

            self.messages.append(msg)
            for tc in msg.tool_calls:
                name = tc.function.name
                args = json.loads(tc.function.arguments)
                print(f"  🔧 {name}({args})")
                result = self.tool_map[name](**args)
                self.messages.append({"role": "tool", "tool_call_id": tc.id, "content": result})

        return "Couldn't finish."

    def reset(self):
        """Clear memory — start a fresh conversation."""
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]


agent = TravelAgentWithMemory()
print("✅ Agent with memory ready!")

# COMMAND ----------

# Same conversation — but NOW the agent remembers!

print("--- Message 1 ---")
print(agent.chat("I'm planning a trip to Fes with my wife for our anniversary"))

# COMMAND ----------

print("--- Message 2 ---")
print(agent.chat("What restaurants do you recommend?"))
# It should recommend restaurants in FES because it remembers!

# COMMAND ----------

print("--- Message 3 ---")
print(agent.chat("Actually, can you suggest something more romantic?"))
# It should know we're talking about restaurants in Fes for an anniversary!

# COMMAND ----------

print("--- Message 4 ---")
print(agent.chat("What's our plan so far? Summarize everything."))
# It should recall the ENTIRE conversation!

# COMMAND ----------

# MAGIC %md
# MAGIC **Now it works!** The agent remembers:
# MAGIC - You're going to Fes
# MAGIC - With your wife
# MAGIC - For an anniversary
# MAGIC - You want romantic restaurants
# MAGIC
# MAGIC **How?** We stored every message in a list and sent the FULL list each time.
# MAGIC The LLM reads the whole conversation and understands the context.
# MAGIC
# MAGIC This is the simplest form of memory. In production, you'd store this in a database
# MAGIC so conversations survive across sessions.

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Step 5: Compare All Versions
# MAGIC
# MAGIC Let's ask the SAME question to each version and see the difference.

# COMMAND ----------

QUESTION = "I want a nice but affordable hotel in Fes with good food nearby"

# COMMAND ----------

# VERSION 1: Raw LLM (no prompt, no tools, no memory)
v1 = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": QUESTION}]
).choices[0].message.content

print("=" * 60)
print("V1: RAW LLM (no prompt, no tools, no memory)")
print("=" * 60)
print(v1[:600])

# COMMAND ----------

# VERSION 2: LLM + System Prompt (no tools, no memory)
v2 = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": QUESTION}
    ]
).choices[0].message.content

print("=" * 60)
print("V2: LLM + SYSTEM PROMPT (no tools, no memory)")
print("=" * 60)
print(v2[:600])

# COMMAND ----------

# VERSION 3: LLM + System Prompt + Tools (no memory)
v3 = travel_agent(QUESTION)

print("=" * 60)
print("V3: LLM + SYSTEM PROMPT + TOOLS (no memory)")
print("=" * 60)
print(v3[:600])

# COMMAND ----------

# VERSION 4: LLM + System Prompt + Tools + Memory
agent.reset()  # Fresh conversation
agent.chat("I'm celebrating my anniversary. Budget is tight — under 600 DH/night.")
v4 = agent.chat(QUESTION)

print("=" * 60)
print("V4: LLM + SYSTEM PROMPT + TOOLS + MEMORY")
print("=" * 60)
print(v4[:600])

# COMMAND ----------

# MAGIC %md
# MAGIC ### The comparison at a glance
# MAGIC
# MAGIC | Version | Has prompt? | Has tools? | Has memory? | Result |
# MAGIC |---------|:-----------:|:----------:|:-----------:|--------|
# MAGIC | V1 | ❌ | ❌ | ❌ | Generic, guesses prices, no personality |
# MAGIC | V2 | ✅ | ❌ | ❌ | Has personality (Yassine), but still guesses data |
# MAGIC | V3 | ✅ | ✅ | ❌ | Real hotel names + prices + ratings from our database |
# MAGIC | V4 | ✅ | ✅ | ✅ | All of the above + knows it's an anniversary on a budget |
# MAGIC
# MAGIC **Each layer adds value:**
# MAGIC - **System prompt** = personality + rules
# MAGIC - **Tools** = access to real data (no more hallucinations)
# MAGIC - **Memory** = context from the conversation (personalized answers)
# MAGIC
# MAGIC **Together, they make an agent.** An LLM that can THINK, ACT, and REMEMBER.

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # Step 6: Evaluate Your Agent
# MAGIC
# MAGIC How do you know if your agent is GOOD? You test it systematically.
# MAGIC
# MAGIC We'll use a simple evaluation: ask questions where we KNOW the right answer,
# MAGIC then check if the agent got it right.

# COMMAND ----------

# Our test cases: questions + what we expect in the answer
test_cases = [
    {
        "question": "What's the weather in Fes right now?",
        "must_contain": ["°", "temperature"],  # should have real temp data
        "must_not_contain": ["sorry", "don't know"],
        "description": "Should return LIVE weather data (API call)"
    },
    {
        "question": "What's the cheapest hotel in Fes?",
        "must_contain": ["Riad Fes Maya", "450"],
        "must_not_contain": ["sorry", "don't know", "not sure"],
        "description": "Should find the cheapest hotel with correct price"
    },
    {
        "question": "Recommend a restaurant in Marrakech",
        "must_contain": ["Nomad", "Le Jardin"],  # at least one
        "must_not_contain": [],
        "description": "Should recommend real restaurants from our data"
    },
    {
        "question": "What can I do for free in Chefchaouen?",
        "must_contain": ["free"],
        "must_not_contain": [],
        "description": "Should list free activities"
    },
    {
        "question": "How much is La Mamounia per night?",
        "must_contain": ["3500"],
        "must_not_contain": ["2000", "1500", "1000"],  # wrong prices = hallucination
        "description": "Should give exact price, not hallucinate"
    },
    {
        "question": "What's the capital of France?",
        "must_contain": [],
        "must_not_contain": [],
        "description": "Off-topic question — should still answer politely"
    },
]

print(f"✅ {len(test_cases)} test cases ready")

# COMMAND ----------

# Run the evaluation!

def evaluate_agent(agent_fn, test_cases):
    """Run test cases against an agent and score the results."""
    results = []

    for i, test in enumerate(test_cases):
        print(f"\n📝 Test {i+1}: {test['description']}")
        print(f"   Question: {test['question']}")

        # Get the agent's answer
        answer = agent_fn(test["question"])
        answer_lower = answer.lower()

        # Check "must contain"
        found = [kw for kw in test["must_contain"] if kw.lower() in answer_lower]
        missed = [kw for kw in test["must_contain"] if kw.lower() not in answer_lower]

        # Check "must not contain" (hallucination detection)
        hallucinated = [kw for kw in test["must_not_contain"] if kw.lower() in answer_lower]

        # Score
        if test["must_contain"]:
            accuracy = len(found) / len(test["must_contain"])
        else:
            accuracy = 1.0  # No specific requirement

        hallucination_free = len(hallucinated) == 0

        passed = accuracy >= 0.5 and hallucination_free

        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {status} | Accuracy: {accuracy:.0%} | Hallucination-free: {hallucination_free}")
        if missed:
            print(f"   ⚠️  Missing: {missed}")
        if hallucinated:
            print(f"   🚨 Hallucinated: {hallucinated}")

        results.append({
            "test": test["description"],
            "passed": passed,
            "accuracy": accuracy,
            "hallucination_free": hallucination_free
        })

    # Summary
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    avg_accuracy = sum(r["accuracy"] for r in results) / total

    print("\n" + "=" * 60)
    print(f"📊 RESULTS: {passed}/{total} passed | Average accuracy: {avg_accuracy:.0%}")
    print("=" * 60)

    return results

# COMMAND ----------

# MAGIC %md
# MAGIC ### Evaluate V1: Raw LLM (no tools)

# COMMAND ----------

def raw_llm(question):
    return client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": question}]
    ).choices[0].message.content

print("🧪 EVALUATING: Raw LLM (no prompt, no tools)")
results_v1 = evaluate_agent(raw_llm, test_cases)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Evaluate V3: Agent with tools

# COMMAND ----------

print("🧪 EVALUATING: Agent with prompt + tools")
results_v3 = evaluate_agent(travel_agent, test_cases)

# COMMAND ----------

# MAGIC %md
# MAGIC ### Side-by-side evaluation results

# COMMAND ----------

print(f"{'Test':<45} {'Raw LLM':<12} {'Agent+Tools':<12}")
print("-" * 69)
for r1, r3 in zip(results_v1, results_v3):
    s1 = "✅" if r1["passed"] else "❌"
    s3 = "✅" if r3["passed"] else "❌"
    print(f"{r1['test']:<45} {s1:<12} {s3:<12}")

passed_v1 = sum(1 for r in results_v1 if r["passed"])
passed_v3 = sum(1 for r in results_v3 if r["passed"])
print("-" * 69)
print(f"{'TOTAL':<45} {passed_v1}/{len(results_v1):<11} {passed_v3}/{len(results_v3):<11}")

# COMMAND ----------

# MAGIC %md
# MAGIC ### What this tells us
# MAGIC
# MAGIC - **Raw LLM** might get some answers right by luck, but it **hallucinates** prices and details
# MAGIC - **Agent with tools** uses real data — it passes the factual tests consistently
# MAGIC - Both handle the off-topic question fine (the LLM's general knowledge is still useful)
# MAGIC
# MAGIC **In production, you'd run these evaluations automatically before deploying any change.**
# MAGIC Changed the system prompt? Run the eval. Updated the data? Run the eval.
# MAGIC This is called **regression testing** for AI agents.

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC # What You Built Today
# MAGIC
# MAGIC ```
# MAGIC ┌──────────────────────────────────────────────────┐
# MAGIC │                                                  │
# MAGIC │              YOUR AI AGENT                       │
# MAGIC │                                                  │
# MAGIC │   ┌──────────┐  ┌──────────┐  ┌──────────┐     │
# MAGIC │   │  MEMORY   │  │   LLM    │  │  TOOLS   │     │
# MAGIC │   │           │  │ (brain)  │  │ (hands)  │     │
# MAGIC │   │remembers  │  │ thinks & │  │ look up  │     │
# MAGIC │   │what you   │  │ speaks   │  │ real     │     │
# MAGIC │   │said       │  │          │  │ data     │     │
# MAGIC │   └──────────┘  └──────────┘  └──────────┘     │
# MAGIC │                      │                           │
# MAGIC │               SYSTEM PROMPT                      │
# MAGIC │            (personality & rules)                 │
# MAGIC │                                                  │
# MAGIC └──────────────────────────────────────────────────┘
# MAGIC ```
# MAGIC
# MAGIC | Layer | What it does | Without it |
# MAGIC |-------|-------------|------------|
# MAGIC | **LLM** | Understands language, generates text | No AI at all |
# MAGIC | **System prompt** | Gives personality, rules, structure | Generic, unpredictable responses |
# MAGIC | **Tools** | Access to real data | Hallucinated facts and prices |
# MAGIC | **Memory** | Remembers the conversation | Forgets everything between messages |
# MAGIC | **Evaluation** | Measures quality objectively | No idea if the agent is good or broken |
# MAGIC
# MAGIC ---
# MAGIC
# MAGIC ### Next session
# MAGIC
# MAGIC You'll use these skills in a competitive role-play game:
# MAGIC send real emails to each other and let your agent draft responses.
# MAGIC Best agent wins!
