# Databricks notebook source

# MAGIC %md
# MAGIC # 🛠️ Setup: Create Unity Catalog Tables for the Workshop
# MAGIC
# MAGIC **Run this notebook ONCE before Session 2.**
# MAGIC
# MAGIC It creates all the tables your AI agent will query — hotels, restaurants, activities,
# MAGIC transport options, cultural events, and practical tips about Morocco.
# MAGIC
# MAGIC Instead of hardcoding data in Python dictionaries, we store everything in
# MAGIC **Unity Catalog tables** — the same way you'd work with data in production.
# MAGIC
# MAGIC > **Before you start:** Attach **Serverless** compute (top-right corner → Connect → Serverless)

# COMMAND ----------

# MAGIC %md
# MAGIC ## What is Unity Catalog?
# MAGIC
# MAGIC Unity Catalog is Databricks' **data governance layer**. Think of it as a giant organized filing cabinet for ALL your data.
# MAGIC
# MAGIC ```
# MAGIC Unity Catalog
# MAGIC └── Catalog (like a database server)       → e.g., "main"
# MAGIC     └── Schema (like a database)            → e.g., "morocco_travel"
# MAGIC         └── Table (like a spreadsheet)      → e.g., "hotels"
# MAGIC             └── Rows & Columns              → actual data
# MAGIC ```
# MAGIC
# MAGIC **Why use it instead of Python dictionaries?**
# MAGIC
# MAGIC | Python dictionary | Unity Catalog table |
# MAGIC |-------------------|---------------------|
# MAGIC | Lives only in your notebook | Persists forever — available to anyone |
# MAGIC | No access control | Fine-grained permissions (who can read/write) |
# MAGIC | No versioning | Full audit trail — who changed what, when |
# MAGIC | Limited to notebook memory | Scales to petabytes |
# MAGIC | Hard to share | Any notebook, pipeline, or app can query it |
# MAGIC | No schema enforcement | Columns have types — catches errors early |
# MAGIC
# MAGIC **In short:** Unity Catalog tables are the production-grade way to store data on Databricks.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 1: Create the catalog and schema

# COMMAND ----------

# ✏️ EDIT THIS — use a catalog you have access to
# On the free trial, "main" works. In a shared workspace, use your own catalog.
CATALOG = "main"
SCHEMA = "morocco_travel"

spark.sql(f"USE CATALOG {CATALOG}")
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
spark.sql(f"USE SCHEMA {SCHEMA}")

print(f"✅ Using {CATALOG}.{SCHEMA}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 2: Create and populate the tables
# MAGIC
# MAGIC We'll create 6 tables covering everything a travel agent needs to know about Morocco.

# COMMAND ----------

# MAGIC %md
# MAGIC ### 🏨 Hotels

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE TABLE hotels (
  city STRING,
  name STRING,
  price_dh INT,
  rating DOUBLE,
  type STRING,
  neighborhood STRING,
  highlights STRING
)
""")

spark.sql("""
INSERT INTO hotels VALUES
  -- Marrakech
  ('marrakech', 'Riad Yasmine', 550, 4.7, 'instagram-famous riad', 'Medina', 'Famous pool, rooftop terrace, photogenic interiors'),
  ('marrakech', 'La Mamounia', 3500, 4.9, 'legendary palace', 'Hivernage', 'Churchill''s favorite, gardens, spa, 5-star luxury'),
  ('marrakech', 'Riad Kniza', 800, 4.6, 'charming riad', 'Medina', 'Quiet location, traditional hammam, art collection'),
  ('marrakech', 'Hostel Waka Waka', 120, 4.3, 'hostel', 'Medina', 'Rooftop terrace, social atmosphere, walking distance to Jemaa el-Fnaa'),
  ('marrakech', 'Riad BE', 650, 4.5, 'boutique riad', 'Medina', 'Modern design, plunge pool, excellent breakfast'),
  ('marrakech', 'Les Jardins de la Koutoubia', 1800, 4.7, 'luxury hotel', 'Medina', 'Pool, spa, views of Koutoubia Mosque'),
  -- Fes
  ('fes', 'Riad Fes Maya', 450, 4.8, 'traditional riad', 'Fes el-Bali', 'Authentic decor, courtyard with fountain, cooking classes'),
  ('fes', 'Hotel Sahrai', 1200, 4.5, 'luxury hotel', 'Nouvelle Ville', 'Infinity pool, panoramic medina views, modern design'),
  ('fes', 'Dar Bensouda', 650, 4.9, 'boutique riad', 'Fes el-Bali', '14th century palace, stunning architecture, quiet retreat'),
  ('fes', 'Dar Batha', 350, 4.5, 'budget riad', 'Fes el-Bali', 'Great value, friendly staff, near Bou Inania Madrasa'),
  ('fes', 'Riad Laaroussa', 900, 4.8, 'heritage riad', 'Fes el-Bali', '17th century mansion, pool, award-winning restaurant'),
  -- Chefchaouen
  ('chefchaouen', 'Casa Perleta', 350, 4.8, 'blue city gem', 'Medina', 'Stunning blue-washed walls, rooftop views, cozy rooms'),
  ('chefchaouen', 'Lina Ryad & Spa', 700, 4.7, 'spa retreat', 'Medina', 'Hammam, spa treatments, panoramic terrace'),
  ('chefchaouen', 'Dar Echchaouen', 400, 4.4, 'guesthouse', 'Medina', 'Family-run, homemade breakfast, garden courtyard'),
  -- Essaouira
  ('essaouira', 'Riad Dar Maya', 500, 4.6, 'seaside riad', 'Medina', 'Ocean views, rooftop terrace, steps from the port'),
  ('essaouira', 'Villa Maroc', 750, 4.7, 'boutique hotel', 'Medina', 'Converted merchant house, library, sea-facing rooms'),
  ('essaouira', 'Heure Bleue Palais', 1400, 4.8, 'luxury hotel', 'Medina', 'Rooftop pool, cinema room, refined dining'),
  -- Merzouga (Sahara)
  ('merzouga', 'Luxury Desert Camp Erg Chebbi', 900, 4.6, 'desert camp', 'Erg Chebbi', 'Glamping tents, camel trek included, Berber music'),
  ('merzouga', 'Riad Madu', 350, 4.5, 'budget riad', 'Merzouga village', 'Simple but clean, desert tours arranged, friendly host'),
  ('merzouga', 'Kasbah Hotel Tombouctou', 600, 4.4, 'kasbah hotel', 'Merzouga village', 'Pool, desert views, 4x4 excursions'),
  -- Tangier
  ('tangier', 'El Muniria', 300, 4.2, 'historic hotel', 'Medina', 'Beat Generation history, where Burroughs wrote Naked Lunch'),
  ('tangier', 'Nord-Pinus Tanger', 1600, 4.7, 'luxury hotel', 'Medina', 'Stylish interiors, rooftop restaurant, Strait of Gibraltar views'),
  -- Rabat
  ('rabat', 'Riad Dar El Kebira', 400, 4.5, 'traditional riad', 'Kasbah des Oudaias', 'Inside the historic kasbah, ocean breezes, peaceful garden'),
  ('rabat', 'The View Hotel', 550, 4.3, 'modern hotel', 'Agdal', 'Business-friendly, rooftop pool, central location')
""")

print(f"✅ Hotels table created — {spark.sql('SELECT COUNT(*) FROM hotels').collect()[0][0]} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 🍽️ Restaurants

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE TABLE restaurants (
  city STRING,
  name STRING,
  cuisine STRING,
  specialty STRING,
  price_range STRING,
  rating DOUBLE,
  vibe STRING
)
""")

spark.sql("""
INSERT INTO restaurants VALUES
  -- Marrakech
  ('marrakech', 'Nomad', 'Modern Moroccan', 'Spiced lamb burger, rooftop couscous', '100-180 DH', 4.5, 'Trendy rooftop with medina views'),
  ('marrakech', 'Le Jardin', 'Moroccan-Mediterranean', 'Hidden garden tagine, fresh juices', '90-160 DH', 4.7, 'Secret garden oasis in the medina'),
  ('marrakech', 'Café des Épices', 'Moroccan street food', 'Spiced meatball tagine, mint tea', '40-80 DH', 4.4, 'Laid-back terrace overlooking spice square'),
  ('marrakech', 'Al Fassia', 'Traditional Moroccan', 'Lamb tagine with prunes, pastilla', '150-250 DH', 4.8, 'Run by women, institution since 1987'),
  ('marrakech', 'BAROMÈTRE', 'Fusion', 'Moroccan-Asian tapas, craft cocktails', '120-200 DH', 4.3, 'Hip lounge bar, DJ sets on weekends'),
  ('marrakech', 'Jemaa el-Fnaa food stalls', 'Street food', 'Snail soup, grilled meats, fresh orange juice', '15-50 DH', 4.6, 'Iconic open-air food market, a must-do experience'),
  -- Fes
  ('fes', 'Café Clock', 'Moroccan-fusion', 'Camel burger, cultural events', '80-150 DH', 4.6, 'Social hub with live music and storytelling nights'),
  ('fes', 'The Ruined Garden', 'Moroccan-Mediterranean', 'Garden tagine, homemade bread', '120-200 DH', 4.8, 'Dining in a restored ruin, magical atmosphere'),
  ('fes', 'Café Fès el-Bali', 'Traditional', 'Harira soup, msemen, Fassi pastilla', '50-120 DH', 4.4, 'Authentic local spot, no-frills but delicious'),
  ('fes', 'Restaurant Dar Hatim', 'Home-style Moroccan', 'Seven-course family meal', '180-250 DH', 4.9, 'Family home turned restaurant, reservation only'),
  -- Chefchaouen
  ('chefchaouen', 'Bab Ssour', 'Moroccan', 'Goat cheese tagine, fresh trout', '60-100 DH', 4.5, 'Blue-walled terrace, mountain views'),
  ('chefchaouen', 'Casa Aladdin', 'Moroccan-International', 'Rooftop pizza, Moroccan salads', '70-130 DH', 4.3, 'Best rooftop panorama in the blue city'),
  -- Essaouira
  ('essaouira', 'Fish Market Grills', 'Seafood', 'Choose-your-own-fish grilled on the spot', '50-120 DH', 4.7, 'Ultra-fresh, pick your fish at the port stalls'),
  ('essaouira', 'Taros', 'Moroccan-European', 'Seafood pastilla, live jazz', '100-180 DH', 4.5, 'Rooftop bar with ocean sunset views'),
  -- Tangier
  ('tangier', 'El Morocco Club', 'Moroccan-French', 'Seafood tagine, art deco cocktails', '150-250 DH', 4.6, 'Glamorous 1930s vibe, feels like a film set'),
  ('tangier', 'Salon Bleu', 'Moroccan', 'Traditional breakfast, panoramic sea views', '60-120 DH', 4.4, 'Multi-level terrace in the kasbah'),
  -- Merzouga
  ('merzouga', 'Café du Sud', 'Berber cuisine', 'Desert pizza, Berber tagine', '60-100 DH', 4.3, 'Simple but authentic, run by local Berber family')
""")

print(f"✅ Restaurants table created — {spark.sql('SELECT COUNT(*) FROM restaurants').collect()[0][0]} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 🎯 Activities

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE TABLE activities (
  city STRING,
  name STRING,
  price_dh INT,
  duration STRING,
  category STRING,
  description STRING
)
""")

spark.sql("""
INSERT INTO activities VALUES
  -- Marrakech
  ('marrakech', 'Jemaa el-Fnaa at sunset', 0, '2 hours', 'culture', 'Watch snake charmers, musicians, and storytellers as the square comes alive'),
  ('marrakech', 'Jardin Majorelle', 70, '1.5 hours', 'nature', 'Yves Saint Laurent''s cobalt blue garden, cacti collection, Berber museum'),
  ('marrakech', 'Traditional hammam experience', 250, '2 hours', 'wellness', 'Steam bath, black soap scrub, and massage — a Moroccan ritual'),
  ('marrakech', 'Atlas Mountains day trip', 400, 'full day', 'adventure', 'Visit Berber villages, hike waterfalls, lunch with a local family'),
  ('marrakech', 'Cooking class', 350, '4 hours', 'food', 'Learn to make tagine, couscous, and pastilla from a local chef'),
  ('marrakech', 'Souk shopping tour with guide', 200, '3 hours', 'shopping', 'Navigate the maze-like souks with a local who knows the best artisans'),
  ('marrakech', 'Hot air balloon over Palmeraie', 1500, '3 hours', 'adventure', 'Sunrise flight over palm groves and Atlas Mountains'),
  -- Fes
  ('fes', 'Medina guided tour', 200, '3 hours', 'culture', 'Get lost (on purpose) in the world''s largest car-free urban zone'),
  ('fes', 'Leather tanneries visit', 0, '1 hour', 'culture', 'See the famous Chouara tannery — free entry, tip the guide'),
  ('fes', 'Cooking class', 350, '4 hours', 'food', 'Make Fassi specialties: pastilla, harira soup, briouats'),
  ('fes', 'Bou Inania Madrasa', 20, '45 min', 'history', '14th century Islamic school with stunning carved cedar and zellige tilework'),
  ('fes', 'Pottery workshop in Fes', 150, '2 hours', 'craft', 'Paint your own Fassi ceramics using traditional blue-and-white patterns'),
  ('fes', 'Merenid Tombs viewpoint', 0, '30 min', 'nature', 'Panoramic sunset views over the entire medina — one of the best photo spots'),
  -- Chefchaouen
  ('chefchaouen', 'Blue city photography walk', 0, '2 hours', 'culture', 'Wander the blue-washed alleys — every corner is a photo opportunity'),
  ('chefchaouen', 'Akchour waterfalls hike', 0, 'half day', 'adventure', 'Trek through the Rif Mountains to stunning waterfalls and the God''s Bridge'),
  ('chefchaouen', 'Spanish mosque sunset', 0, '1 hour', 'nature', 'Short uphill walk rewards you with the best sunset view of the blue city'),
  ('chefchaouen', 'Ras El Maa waterfall', 0, '30 min', 'nature', 'Where locals wash carpets and kids swim — charming and authentic'),
  -- Essaouira
  ('essaouira', 'Windsurfing lesson', 350, '2 hours', 'adventure', 'Essaouira is Africa''s wind city — perfect for beginners'),
  ('essaouira', 'Ramparts walk', 0, '1 hour', 'history', 'Walk the 18th-century Portuguese fortifications along the Atlantic'),
  ('essaouira', 'Gnaoua music experience', 0, '1 hour', 'culture', 'Listen to traditional Gnaoua spiritual music in the medina'),
  ('essaouira', 'Argan oil cooperative visit', 0, '1 hour', 'culture', 'See women''s cooperatives making argan oil by hand — buy direct'),
  -- Merzouga
  ('merzouga', 'Camel trek into Erg Chebbi', 350, '2 hours', 'adventure', 'Ride into the Sahara dunes at sunset — overnight camp optional'),
  ('merzouga', 'Sandboarding', 150, '1.5 hours', 'adventure', 'Surf the sand dunes — no experience needed'),
  ('merzouga', 'Stargazing in the Sahara', 0, '2 hours', 'nature', 'Zero light pollution — the Milky Way is jaw-dropping'),
  ('merzouga', '4x4 desert tour', 500, 'half day', 'adventure', 'Visit nomad families, oases, and fossil sites'),
  -- Tangier
  ('tangier', 'Caves of Hercules', 60, '1 hour', 'history', 'Mythical cave with an Africa-shaped opening to the Atlantic'),
  ('tangier', 'Kasbah Museum', 20, '1 hour', 'history', 'Former sultan''s palace with artifacts from Roman to Islamic periods'),
  ('tangier', 'Cap Spartel', 0, '1 hour', 'nature', 'Where the Atlantic meets the Mediterranean — stunning lighthouse views')
""")

print(f"✅ Activities table created — {spark.sql('SELECT COUNT(*) FROM activities').collect()[0][0]} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 🚌 Transport Options

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE TABLE transport (
  from_city STRING,
  to_city STRING,
  mode STRING,
  duration STRING,
  price_dh INT,
  frequency STRING,
  tips STRING
)
""")

spark.sql("""
INSERT INTO transport VALUES
  ('marrakech', 'fes', 'train (ONCF)', '7 hours', 200, 'Several daily', 'Book first class for comfort. Scenic route through the countryside'),
  ('marrakech', 'fes', 'bus (CTM)', '6 hours', 150, 'Several daily', 'AC bus, comfortable. Book online at ctm.ma'),
  ('marrakech', 'fes', 'shared taxi (grand taxi)', '5 hours', 250, 'When full (6 passengers)', 'Faster but less comfortable. Negotiate price before boarding'),
  ('marrakech', 'essaouira', 'bus (Supratours)', '3 hours', 80, '4-5 daily', 'Beautiful coastal road. Supratours is the most comfortable'),
  ('marrakech', 'chefchaouen', 'bus (CTM)', '9 hours', 200, '1 daily (night bus)', 'Overnight bus. Or go via Fes for a more comfortable route'),
  ('fes', 'chefchaouen', 'bus (CTM)', '4 hours', 75, '2 daily', 'Scenic mountain road through the Rif. Sit on the right for best views'),
  ('fes', 'chefchaouen', 'shared taxi', '3 hours', 100, 'When full', 'Faster but winding road — take motion sickness pills if needed'),
  ('marrakech', 'merzouga', 'bus (Supratours)', '10 hours', 200, '1 daily', 'Long journey. Most people break it up with a night in Ouarzazate'),
  ('marrakech', 'merzouga', 'private car/tour', '9 hours', 1500, 'On demand', 'Stops at Ait Benhaddou, Todra Gorge, Dades Valley along the way'),
  ('tangier', 'chefchaouen', 'bus (CTM)', '3 hours', 60, '3 daily', 'Easy day trip or one-way connection'),
  ('tangier', 'fes', 'train (ONCF)', '4.5 hours', 150, 'Several daily', 'New high-speed section makes this faster than it used to be'),
  ('casablanca', 'marrakech', 'train (ONCF)', '2.5 hours', 130, 'Every 1-2 hours', 'Frequent service, very reliable. Book at oncf.ma'),
  ('casablanca', 'tangier', 'train (Al Boraq TGV)', '2 hours', 200, 'Several daily', 'Africa''s first high-speed train! Reaches 320 km/h'),
  ('casablanca', 'rabat', 'train (ONCF)', '1 hour', 50, 'Every 30 min', 'Commuter-level frequency, very convenient'),
  ('essaouira', 'marrakech', 'bus (Supratours)', '3 hours', 80, '4-5 daily', 'Same route back. Buy return ticket for small discount')
""")

print(f"✅ Transport table created — {spark.sql('SELECT COUNT(*) FROM transport').collect()[0][0]} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 🎪 Cultural Events & Festivals

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE TABLE festivals (
  name STRING,
  city STRING,
  month STRING,
  duration_days INT,
  description STRING,
  price_dh INT,
  tips STRING
)
""")

spark.sql("""
INSERT INTO festivals VALUES
  ('Gnaoua World Music Festival', 'essaouira', 'June', 4, 'World-renowned music festival blending Gnaoua, jazz, and world music. Free outdoor concerts', 0, 'Book accommodation months in advance — the city fills up completely'),
  ('Fes Festival of World Sacred Music', 'fes', 'June', 9, 'Spiritual music from every tradition — Sufi, Gospel, Hindu chanting — in stunning historic venues', 200, 'Evening concerts in Bab al-Makina are magical. Day concerts are free'),
  ('Rose Festival', 'kelaat mgouna', 'May', 3, 'Celebrates the rose harvest in the Valley of Roses. Parades, music, crowning of the Rose Queen', 0, 'Buy rosewater and rose products directly from cooperatives — freshest quality'),
  ('Marrakech International Film Festival', 'marrakech', 'November', 7, 'Star-studded film festival with free outdoor screenings at Jemaa el-Fnaa', 0, 'Free outdoor screenings are open to everyone — arrive early for good spots'),
  ('Tan-Tan Moussem', 'tan-tan', 'September', 3, 'UNESCO-recognized gathering of nomadic tribes. Camel races, traditional music, Sahrawi culture', 0, 'Unique opportunity to see authentic nomadic traditions — very few tourists'),
  ('Tanjazz Festival', 'tangier', 'September', 4, 'Jazz festival in venues across Tangier — intimate clubs, rooftop bars, and historic theaters', 150, 'Some free concerts in public squares. Paid shows in historic venues'),
  ('Date Festival', 'erfoud', 'October', 3, 'Celebrates the date harvest near the Sahara. Tastings, folklore shows, camel markets', 0, 'Combine with a trip to Merzouga — only 1 hour away'),
  ('National Folklore Festival', 'marrakech', 'July', 10, 'Traditional music and dance troupes from every region of Morocco perform at El Badi Palace', 50, 'Evening shows under the stars in the ruined palace are unforgettable')
""")

print(f"✅ Festivals table created — {spark.sql('SELECT COUNT(*) FROM festivals').collect()[0][0]} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ### 💡 Practical Travel Tips

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE TABLE travel_tips (
  category STRING,
  tip STRING,
  importance STRING
)
""")

spark.sql("""
INSERT INTO travel_tips VALUES
  ('money', 'Moroccan Dirham (MAD/DH) is the currency. 1 EUR ≈ 11 MAD, 1 USD ≈ 10 MAD', 'essential'),
  ('money', 'ATMs are everywhere in cities. Use bank ATMs (not standalone ones) to avoid fees', 'essential'),
  ('money', 'Many places are cash-only, especially in medinas. Always carry small bills', 'essential'),
  ('money', 'Tipping: 10-15% in restaurants, 10-20 DH for guides, 5-10 DH for bag carriers', 'important'),
  ('money', 'Haggling is expected in souks! Start at 30-40% of the asking price', 'important'),
  ('safety', 'Morocco is very safe for tourists. Use common sense as you would anywhere', 'essential'),
  ('safety', 'Beware of unofficial guides in medinas — politely decline or agree on a price upfront', 'important'),
  ('safety', 'Keep valuables in hotel safes. Carry a copy of your passport, not the original', 'important'),
  ('culture', 'Dress modestly, especially outside tourist areas. Shoulders and knees covered', 'important'),
  ('culture', 'Remove shoes before entering mosques (non-Muslims can enter Hassan II Mosque in Casablanca)', 'essential'),
  ('culture', 'Learn basic greetings in Darija — locals appreciate the effort enormously', 'important'),
  ('culture', 'Friday is the holy day — some shops close for Friday prayer (12-2 PM)', 'good to know'),
  ('culture', 'During Ramadan, avoid eating/drinking in public during daylight hours out of respect', 'essential'),
  ('food', 'Tap water is not safe to drink — buy bottled water (5-10 DH everywhere)', 'essential'),
  ('food', 'Street food is generally safe if the stall is busy — high turnover means fresh food', 'important'),
  ('food', 'Moroccan mint tea is a social ritual — never refuse a cup offered by a shopkeeper', 'good to know'),
  ('food', 'Try these must-eat dishes: tagine, couscous (Friday dish), pastilla, harira, msemen', 'good to know'),
  ('transport', 'Download the ONCF app for train schedules and tickets', 'important'),
  ('transport', 'Petits taxis (small taxis) are for within cities. Insist they use the meter!', 'essential'),
  ('transport', 'Grands taxis (large shared taxis) connect cities. Price is per seat, not per car', 'important'),
  ('transport', 'Ride-hailing apps: inDrive and Careem work in major Moroccan cities', 'good to know'),
  ('language', 'Official languages: Arabic (Darija dialect) and Amazigh (Berber). French is widely spoken', 'essential'),
  ('language', 'Salam alaykum = Hello (peace be upon you) — the universal greeting', 'essential'),
  ('language', 'Shukran = Thank you. Bslama = Goodbye. La shukran = No thank you', 'essential'),
  ('language', 'Bshhal? = How much? Essential for shopping in souks', 'important')
""")

print(f"✅ Travel tips table created — {spark.sql('SELECT COUNT(*) FROM travel_tips').collect()[0][0]} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 3: Verify everything was created

# COMMAND ----------

tables = ["hotels", "restaurants", "activities", "transport", "festivals", "travel_tips"]

print(f"📊 Tables in {CATALOG}.{SCHEMA}:\n")
for table in tables:
    count = spark.sql(f"SELECT COUNT(*) as cnt FROM {table}").collect()[0]["cnt"]
    print(f"  ✅ {table:<20} → {count} rows")

print(f"\n🎉 Setup complete! Your data is ready in Unity Catalog.")
print(f"   You can now run Session 2 — the agent will query these tables.")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Step 4: Quick preview of each table
# MAGIC
# MAGIC Let's see what the data looks like:

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM hotels WHERE city = 'marrakech' ORDER BY price_dh

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM restaurants WHERE city = 'fes'

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM activities WHERE city = 'marrakech' AND category = 'adventure'

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM transport WHERE from_city = 'marrakech' ORDER BY price_dh

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM festivals ORDER BY month

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT * FROM travel_tips WHERE importance = 'essential' ORDER BY category

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## You're done!
# MAGIC
# MAGIC All 6 tables are now stored in Unity Catalog. Here's what you created:
# MAGIC
# MAGIC | Table | What it contains | Rows |
# MAGIC |-------|-----------------|------|
# MAGIC | `hotels` | Accommodations across 7 cities with prices, ratings, highlights | 24 |
# MAGIC | `restaurants` | Dining spots with cuisine type, price range, vibe | 17 |
# MAGIC | `activities` | Things to do with prices, duration, category | 28 |
# MAGIC | `transport` | How to get between cities — train, bus, taxi, car | 15 |
# MAGIC | `festivals` | Cultural events and festivals by month | 8 |
# MAGIC | `travel_tips` | Practical advice for visitors organized by category | 25 |
# MAGIC
# MAGIC **Next step:** Open `02_session` and run it — your agent will now query these tables instead of hardcoded dictionaries!
