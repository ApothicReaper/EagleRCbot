import discord
import json
from discord.ext import commands, tasks
from datetime import datetime
from flask import Flask
import threading
import requests
import os
import csv
import io

# --------- Keepalive Web Server ---------
app = Flask('')

@app.route('/')
def home():
    return "🚀 Eaglepoint RC Bot is alive! 🌟"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = threading.Thread(target=run)
    t.start()

# --------- Discord Bot Setup ---------
intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

WEATHER_API_KEY = os.getenv('WEATHER_API_KEY')
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')
REPLIT_URL = os.getenv('REPLIT_URL')

EVENTS_FILE = 'events.json'

# --------- Helper Functions ---------
def load_events():
    if os.path.exists(EVENTS_FILE):
        with open(EVENTS_FILE, 'r') as f:
            data = json.load(f)
            print("DEBUG loaded events:", data)
            # Ensure data is a list of dicts with 'datetime' key
            if isinstance(data, list):
                valid_events = []
                for e in data:
                    if isinstance(e, dict) and 'datetime' in e:
                        valid_events.append(e)
                    else:
                        print("WARNING: Skipping invalid event entry:", e)
                return valid_events
            else:
                print("WARNING: events.json does not contain a list")
                return []
    return []

def save_events(events):
    with open(EVENTS_FILE, 'w') as f:
        json.dump(events, f, indent=2)

# --------- Tasks ---------
@tasks.loop(minutes=3)
async def self_ping():
    try:
        if REPLIT_URL:
            requests.get(REPLIT_URL)
        else:
            requests.get('http://localhost:8080/')
    except Exception as e:
        print(f"⚠️ Self ping failed: {e}")

@tasks.loop(minutes=10)
async def clean_past_events():
    now = datetime.utcnow()
    events = load_events()
    future_events = [
        e for e in events if datetime.fromisoformat(e['datetime']) > now
    ]
    if len(future_events) < len(events):
        save_events(future_events)
        print(f"🧹 Removed {len(events) - len(future_events)} past event(s).")

# --------- Checks ---------
def is_admin():
    def predicate(ctx):
        return ctx.author.guild_permissions.administrator
    return commands.check(predicate)

# --------- Events ---------
@bot.event
async def on_ready():
    print(f'✅ Logged in as {bot.user}')

    if not self_ping.is_running():
        self_ping.start()

    if not clean_past_events.is_running():
        clean_past_events.start()

# --------- Commands ---------
@bot.command(name='help')
async def help_command(ctx):
    help_text = """
📚 **Eaglepoint RC Club Bot Commands:**
• `!upload results` — Upload competition results (admin only) 📤
• `!weather` — Current weather at Eaglepoint 🌦️🌡️
• `!about` — About the Eaglepoint RC Club 🦅
• `!help` — This help message ❓
• `!rules` — Club rules and guidelines 📜
• `!results` — Recent competition results 🏆
• `!contact` — Contact info 📞
• `!deleteevent <event_number>` — Delete an upcoming event (admin only) ❌
• `!events` — List of all upcoming events at Eaglepoint RC Club 🏁📅
• `!addevent <event_name> <event_date> — Add a new event to the Eaglepoint RC Club schedule 📅📝 (e.g., !addevent Race Day 2025-08-04T10:00)`
"""
    await ctx.send(help_text)

@bot.command(name='about')
async def about(ctx):
    about_text = """
The Eagle Point RC Car Complex now exclusively offers a 1/8th scale track, which is a bit larger and more challenging compared to smaller scales. This track would typically feature:

• **Clay and dusty**: Ideal for off-road vehicles like buggies and trucks.

• **Varied Terrain**: The track might include jumps, whoops, and sharp turns that test a driver’s control and skill at high speeds.

• **Longer Laps**: 1/8th scale vehicles generally race longer laps compared to smaller scale cars, adding an endurance aspect to the competition.

• **Focus on Racing**: The focus now seems more centered on serious racing events, catering to those with 1/8th scale RC cars, which are popular for their speed, durability, and versatility. These types of races tend to attract both hobbyists and competitive racers looking for a challenging venue to test their skills.

• **Event Hosting**: The track hosts regular 1/8th scale competitions, attracting racers from local and regional areas. This would mean a more competitive and intense atmosphere, with timing systems, pit areas, and possibly live tracking for race results.

• **Community and Experience**: Even though it’s specialized in 1/8th scale, the community aspect remains important. You’ll find experienced racers who are passionate about fine-tuning their cars, as well as new enthusiasts eager to learn. The complex could still have a pit area where people can work on and repair their cars between races.

• **Target Audience**: Since the focus has shifted, it’s primarily for those with 1/8th scale off-road vehicles, which are popular for both Nitro and Electric-powered cars. If you’ve got one of these cars or are looking to get into this kind of racing, this track would be an ideal place to start.
    """
    await ctx.send(about_text)

@bot.command(name='schedule')
async def schedule(ctx):
    await ctx.send(
        "📅 **Upcoming Events:**\n"
        "- 🏁 Race Day: Please see `#event-planning`\n"
        "- ✈️ Practice Session: Usually before races\n"
        "- 🏛️ Annual Meeting: Mid September, 2025"
    )

@bot.command(name='rules')
async def rules(ctx):
    await ctx.send("📜 **Club Rules:**\n1️⃣ Safety first 🦺\n2️⃣ Respect others 🤝\n3️⃣ Follow event guidelines 📋\n4️⃣ Stay within the boundaries 🚫")

@bot.command(name='results')
async def results(ctx):
    await ctx.send("🏆 **Recent Results:**\n🥇 PilotA\n🥈 PilotB\n🥉 PilotC")

@bot.command(name='contact')
async def contact(ctx):
    await ctx.send("📞 **Contact us:**\n✉️ https://www.facebook.com/eaglepointrc\n💬 Discord: https://discord.gg/kS485STmY8")

@bot.command(name='uploadresults', aliases=['upload_results'])
@is_admin()
async def upload_results(ctx):
    if not ctx.message.attachments:
        await ctx.send("❗ Please upload a results file (CSV) with your message.")
        return

    attachment = ctx.message.attachments[0]
    if not attachment.filename.lower().endswith('.csv'):
        await ctx.send("❗ Unsupported file type. Please upload a CSV file.")
        return

    await ctx.send("⏳ Processing results file...")

    try:
        file_bytes = await attachment.read()
        file_str = file_bytes.decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(file_str))

        results = []
        for row in csv_reader:
            pilot = row.get('Pilot') or row.get('Name') or 'Unknown'
            lap_time = row.get('LapTime') or row.get('Time') or None
            lap_num = row.get('LapNumber') or row.get('Lap') or None
            if lap_time and lap_num:
                results.append((pilot, lap_num, lap_time))

        if not results:
            await ctx.send("❗ No valid lap data found in the file.")
            return

        summary = {}
        for pilot, lap_num, lap_time in results:
            try:
                lap_sec = float(lap_time)
            except ValueError:
                lap_sec = None

            if pilot not in summary:
                summary[pilot] = {'laps': 0, 'best': None}

            summary[pilot]['laps'] += 1
            if lap_sec is not None:
                if summary[pilot]['best'] is None or lap_sec < summary[pilot]['best']:
                    summary[pilot]['best'] = lap_sec

        msg_lines = ["🏁 **Uploaded Results Summary:**"]
        for pilot, data in summary.items():
            best_time = f"{data['best']:.2f}s" if data['best'] is not None else "N/A"
            msg_lines.append(f"• {pilot}: {data['laps']} laps, best lap {best_time}")

        await ctx.send("\n".join(msg_lines))

    except Exception as e:
        await ctx.send(f"⚠️ Error processing file: {e}")

@bot.command(name='addevent')
@is_admin()
async def add_event(ctx, date_str: str, *, description: str):
    try:
        event_time = datetime.fromisoformat(date_str)
    except ValueError:
        await ctx.send("❗ Invalid date format. Use `YYYY-MM-DDTHH:MM` (e.g. `2025-08-04T10:00`).")
        return

    events = load_events()
    events.append({
        'datetime': event_time.isoformat(),
        'description': description
    })
    save_events(events)
    await ctx.send(f"✅ Event added:\n📅 {event_time.strftime('%b %d, %Y %H:%M')}\n📝 {description}")

@bot.command(name='events')
async def list_events(ctx):
    now = datetime.utcnow()
    events = load_events()

    upcoming = [
        e for e in events if datetime.fromisoformat(e['datetime']) > now
    ]
    if not upcoming:
        await ctx.send("📭 No upcoming events.")
        return

    upcoming.sort(key=lambda e: e['datetime'])

    msg = "📅 **Upcoming Events:**\n"
    for i, event in enumerate(upcoming, 1):
        event_time = datetime.fromisoformat(event['datetime'])
        msg += f"{i}. {event_time.strftime('%b %d, %Y %H:%M')} UTC — {event['description']}\n"

    await ctx.send(msg)

@bot.command(name='weather')
async def weather(ctx):
    location = "Eagle Point, AU"
    if not WEATHER_API_KEY:
        await ctx.send("⚠️ Weather API key not configured.")
        return

    url = f"http://api.openweathermap.org/data/2.5/weather?q={location}&appid={WEATHER_API_KEY}&units=metric"
    try:
        response = requests.get(url).json()
        if response.get("cod") != 200:
            await ctx.send("❌ Could not fetch weather data.")
            return

        weather_desc = response["weather"][0]["description"].title()
        temp = response["main"]["temp"]
        humidity = response["main"]["humidity"]
        wind_speed = response["wind"]["speed"]  # m/s
        wind_speed_kmh = wind_speed * 3.6

        emoji = "🌤️"
        desc_lower = weather_desc.lower()
        if "rain" in desc_lower:
            emoji = "🌧️"
        elif "cloud" in desc_lower:
            emoji = "☁️"
        elif "clear" in desc_lower:
            emoji = "☀️"
        elif "storm" in desc_lower or "thunder" in desc_lower:
            emoji = "⛈️"
        elif "snow" in desc_lower:
            emoji = "❄️"
        elif "fog" in desc_lower or "mist" in desc_lower:
            emoji = "🌫️"

        await ctx.send(
            f"{emoji} **Weather in {location}:** {weather_desc}\n"
            f"🌡️ Temperature: {temp:.1f}°C\n"
            f"💧 Humidity: {humidity}%\n"
            f"🌬️ Wind Speed: {wind_speed_kmh:.1f} km/h"
        )
    except Exception:
        await ctx.send("⚠️ Error fetching weather data.")

@bot.command(name='deleteevent')
@is_admin()
async def delete_event(ctx, index: int):
    events = load_events()
    now = datetime.utcnow()

    upcoming = [
        e for e in events if datetime.fromisoformat(e['datetime']) > now
    ]

    if not (1 <= index <= len(upcoming)):
        await ctx.send("❗ Invalid event number. Use `!events` to see the correct index.")
        return

    removed_event = upcoming.pop(index - 1)

    remaining = [
        e for e in events if datetime.fromisoformat(e['datetime']) <= now
    ] + upcoming

    save_events(remaining)

    removed_time = datetime.fromisoformat(removed_event['datetime']).strftime('%b %d, %Y %H:%M')
    await ctx.send(f"🗑️ Removed event:\n📅 {removed_time} UTC — {removed_event['description']}")

# --------- Main ---------
if __name__ == "__main__":
    keep_alive()

    print(f"🤖 Discord Token set: {'Yes' if DISCORD_TOKEN else 'No'}")
    print(f"🌦️ Weather API key set: {'Yes' if WEATHER_API_KEY else 'No'}")
    print(f"🔗 Replit URL set: {REPLIT_URL if REPLIT_URL else 'No'}")

    if not DISCORD_TOKEN:
        print("❌ ERROR: Discord bot token is missing! Set DISCORD_TOKEN in your environment.")
    else:
        bot.run(DISCORD_TOKEN)